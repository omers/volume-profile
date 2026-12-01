# Module: the executor Lambda, its schedule and notifications. The AWS provider (and its region)
# comes from the calling configuration, e.g. deploy/prod.
data "aws_caller_identity" "me" {}
data "aws_region" "current" {}

locals {
  package_dir = var.package_dir != "" ? var.package_dir : "${path.module}/../build/package"
}

# ───── Code: deploy/build.sh fills package_dir; the zip (~60 MB) is too big to upload directly, so it goes through S3
data "archive_file" "package" {
  type        = "zip"
  source_dir  = local.package_dir
  output_path = "${path.module}/../build/${var.name}.zip"
}

resource "aws_s3_bucket" "code" {
  bucket        = "${var.name}-code-${data.aws_caller_identity.me.account_id}-${data.aws_region.current.region}"
  force_destroy = true
}

resource "aws_s3_bucket_public_access_block" "code" {
  bucket                  = aws_s3_bucket.code.id
  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

resource "aws_s3_object" "package" {
  bucket      = aws_s3_bucket.code.id
  key         = "${var.name}.zip"
  source      = data.archive_file.package.output_path
  source_hash = data.archive_file.package.output_base64sha256
}

# ───── Function
resource "aws_iam_role" "lambda" {
  name = "${var.name}-lambda"
  assume_role_policy = jsonencode({
    Version   = "2012-10-17"
    Statement = [{ Effect = "Allow", Principal = { Service = "lambda.amazonaws.com" }, Action = "sts:AssumeRole" }]
  })
}

resource "aws_iam_role_policy_attachment" "logs" {
  role       = aws_iam_role.lambda.name
  policy_arn = "arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole"
}

resource "aws_iam_role_policy" "notify" {
  count = var.notify_email == "" ? 0 : 1
  name  = "sns-publish"
  role  = aws_iam_role.lambda.id
  policy = jsonencode({
    Version   = "2012-10-17"
    Statement = [{ Effect = "Allow", Action = "sns:Publish", Resource = aws_sns_topic.notify[0].arn }]
  })
}

resource "aws_cloudwatch_log_group" "lambda" {
  name              = "/aws/lambda/${var.name}"
  retention_in_days = 7
}

resource "aws_lambda_function" "executor" {
  function_name    = var.name
  role             = aws_iam_role.lambda.arn
  runtime          = "python3.12"
  architectures    = ["arm64"]
  handler          = "executor.handler"
  s3_bucket        = aws_s3_object.package.bucket
  s3_key           = aws_s3_object.package.key
  source_code_hash = data.archive_file.package.output_base64sha256
  memory_size      = 256
  timeout          = 180

  environment {
    variables = {
      ALPACA_API_KEY_ID = var.alpaca_api_key_id
      ALPACA_SECRET_KEY = var.alpaca_secret_key
      ALPACA_PAPER      = tostring(var.alpaca_paper)
      DRY_RUN           = tostring(var.dry_run)
      TICKER            = var.ticker
      PROFILE_START     = var.profile_start
      ALLOCATION        = tostring(var.allocation)
      T1_FRACTION       = tostring(var.t1_fraction)
      MIN_T1_PCT        = tostring(var.min_t1_pct)
      PRE_CLOSE_MINUTES = tostring(var.pre_close_minutes)
      NOTIFY_TOPIC_ARN  = var.notify_email == "" ? "" : aws_sns_topic.notify[0].arn
      XDG_CACHE_HOME    = "/tmp"
    }
  }

  depends_on = [aws_cloudwatch_log_group.lambda, aws_iam_role_policy_attachment.logs]
}

# A failed run is not retried: the next scheduled run reconciles anyway
resource "aws_lambda_function_event_invoke_config" "executor" {
  function_name          = aws_lambda_function.executor.function_name
  maximum_retry_attempts = 0
}

# ───── Schedule (EventBridge Scheduler, New York time so it follows daylight saving)
resource "aws_iam_role" "scheduler" {
  name = "${var.name}-scheduler"
  assume_role_policy = jsonencode({
    Version   = "2012-10-17"
    Statement = [{ Effect = "Allow", Principal = { Service = "scheduler.amazonaws.com" }, Action = "sts:AssumeRole" }]
  })
}

resource "aws_iam_role_policy" "scheduler" {
  name = "invoke-executor"
  role = aws_iam_role.scheduler.id
  policy = jsonencode({
    Version   = "2012-10-17"
    Statement = [{ Effect = "Allow", Action = "lambda:InvokeFunction", Resource = aws_lambda_function.executor.arn }]
  })
}

resource "aws_scheduler_schedule" "executor" {
  name                         = var.name
  state                        = var.enabled ? "ENABLED" : "DISABLED"
  schedule_expression          = var.schedule
  schedule_expression_timezone = "America/New_York"

  flexible_time_window {
    mode = "OFF"
  }

  target {
    arn      = aws_lambda_function.executor.arn
    role_arn = aws_iam_role.scheduler.arn
    input    = jsonencode({})

    retry_policy {
      maximum_retry_attempts = 0
    }
  }
}

# ───── Notifications (optional)
resource "aws_sns_topic" "notify" {
  count = var.notify_email == "" ? 0 : 1
  name  = var.name
}

resource "aws_sns_topic_subscription" "email" {
  count     = var.notify_email == "" ? 0 : 1
  topic_arn = aws_sns_topic.notify[0].arn
  protocol  = "email"
  endpoint  = var.notify_email
}

# ───── Alarms: failures the handler can't report itself (timeouts, out of memory, crashes at start-up,
# throttles) and runs that never happened. They email the notify topic; without notify_email they only show
# in the CloudWatch console.
locals {
  alarm_actions = aws_sns_topic.notify[*].arn
}

resource "aws_cloudwatch_metric_alarm" "errors" {
  alarm_name          = "${var.name}-errors"
  alarm_description   = "The executor Lambda failed (exception, timeout, out of memory or crash); see the log group /aws/lambda/${var.name}"
  namespace           = "AWS/Lambda"
  metric_name         = "Errors"
  dimensions          = { FunctionName = aws_lambda_function.executor.function_name }
  statistic           = "Sum"
  period              = 300
  evaluation_periods  = 1
  threshold           = 1
  comparison_operator = "GreaterThanOrEqualToThreshold"
  treat_missing_data  = "notBreaching"
  alarm_actions       = local.alarm_actions
}

resource "aws_cloudwatch_metric_alarm" "throttles" {
  alarm_name          = "${var.name}-throttles"
  alarm_description   = "An executor run was throttled and did not run (runs are not retried)"
  namespace           = "AWS/Lambda"
  metric_name         = "Throttles"
  dimensions          = { FunctionName = aws_lambda_function.executor.function_name }
  statistic           = "Sum"
  period              = 300
  evaluation_periods  = 1
  threshold           = 1
  comparison_operator = "GreaterThanOrEqualToThreshold"
  treat_missing_data  = "notBreaching"
  alarm_actions       = local.alarm_actions
}

# No invocation in a full market hour. CloudWatch time functions are UTC, so the check covers 14:00-19:59 UTC
# on weekdays, which is inside the 9:00-15:45 New York schedule in both summer and winter time (holidays
# included: the schedule still runs then). Hours outside it count as 1. Two hours in a row must be empty,
# because the current hour is still partial when the alarm looks at it. Off while the schedule is paused.
resource "aws_cloudwatch_metric_alarm" "missed_runs" {
  alarm_name          = "${var.name}-missed-runs"
  alarm_description   = "The executor did not run for a whole market hour: check the schedule ${var.name} and the function"
  evaluation_periods  = 2
  datapoints_to_alarm = 2
  threshold           = 1
  comparison_operator = "LessThanThreshold"
  treat_missing_data  = "breaching"
  actions_enabled     = var.enabled
  alarm_actions       = local.alarm_actions

  metric_query {
    id = "invocations"
    metric {
      namespace   = "AWS/Lambda"
      metric_name = "Invocations"
      dimensions  = { FunctionName = aws_lambda_function.executor.function_name }
      stat        = "Sum"
      period      = 3600
    }
  }

  metric_query {
    id         = "filled"
    expression = "FILL(invocations, 0)"
  }

  metric_query {
    id          = "market_hours"
    expression  = "IF(DAY(filled) <= 5 AND HOUR(filled) >= 14 AND HOUR(filled) <= 19, filled, 1)"
    label       = "Invocations in market hours"
    return_data = true
  }
}
