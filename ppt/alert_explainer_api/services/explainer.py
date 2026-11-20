from models import Alert

NEXT_STEPS = {
    "critical": "Investigate immediately and take corrective action.",
    "warning": "Review the affected system and monitor the metric closely.",
    "info": "Review the metric and confirm whether any action is needed.",
}


def _comparison_phrase(metric_value: float, threshold: float) -> str:
    """Describe how the metric value compares with its threshold."""
    if metric_value > threshold:
        return "exceeded"
    if metric_value < threshold:
        return "fell below"
    return "reached"


def generate_explanation(alert: Alert) -> str:
    """Build a plain-language explanation of an alert from its own fields.

    This is rule-based and makes no external call.
    """
    phrase = _comparison_phrase(alert.metric_value, alert.threshold)
    next_step = NEXT_STEPS[alert.severity]
    return (
        f'This {alert.severity} alert from {alert.source} is titled "{alert.title}". '
        f"The {alert.metric_name} metric {phrase} its threshold: "
        f"the current value is {alert.metric_value}, compared with a threshold of {alert.threshold}. "
        f"Recommended next step: {next_step}"
    )
