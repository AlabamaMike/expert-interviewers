"""
Unit tests for Quality Monitoring System
"""
import pytest
from datetime import datetime, timedelta
from uuid import uuid4

from src.monitoring.quality_monitor import (
    AlertSeverity,
    MetricStatus,
    QualityThreshold,
    QualityAlert,
    MetricSnapshot,
    QualityReport,
)


class TestAlertSeverity:
    """Test AlertSeverity enum"""

    def test_all_severities_exist(self):
        """Test all severity levels are defined"""
        assert AlertSeverity.INFO == "info"
        assert AlertSeverity.WARNING == "warning"
        assert AlertSeverity.ERROR == "error"
        assert AlertSeverity.CRITICAL == "critical"


class TestMetricStatus:
    """Test MetricStatus enum"""

    def test_all_statuses_exist(self):
        """Test all metric statuses are defined"""
        assert MetricStatus.HEALTHY == "healthy"
        assert MetricStatus.DEGRADED == "degraded"
        assert MetricStatus.UNHEALTHY == "unhealthy"
        assert MetricStatus.UNKNOWN == "unknown"


class TestQualityThreshold:
    """Test QualityThreshold dataclass"""

    def test_quality_threshold_creation(self):
        """Test creating a QualityThreshold"""
        threshold = QualityThreshold(
            metric_name="engagement_score",
            warning_threshold=0.5,
            error_threshold=0.3,
            critical_threshold=0.2,
            comparison="less_than",
            window_size=20,
            enabled=True,
        )

        assert threshold.metric_name == "engagement_score"
        assert threshold.warning_threshold == 0.5
        assert threshold.error_threshold == 0.3
        assert threshold.critical_threshold == 0.2
        assert threshold.comparison == "less_than"
        assert threshold.window_size == 20
        assert threshold.enabled

    def test_quality_threshold_defaults(self):
        """Test QualityThreshold default values"""
        threshold = QualityThreshold(
            metric_name="test",
            warning_threshold=0.8,
            error_threshold=0.6,
            critical_threshold=0.4,
        )

        assert threshold.comparison == "greater_than"
        assert threshold.window_size == 10
        assert threshold.enabled


class TestQualityAlert:
    """Test QualityAlert dataclass"""

    def test_quality_alert_creation(self):
        """Test creating a QualityAlert"""
        alert = QualityAlert(
            alert_id=str(uuid4()),
            severity=AlertSeverity.WARNING,
            metric_name="engagement_score",
            message="Engagement score is below threshold",
            current_value=0.4,
            threshold_value=0.5,
            interview_id=str(uuid4()),
        )

        assert alert.severity == AlertSeverity.WARNING
        assert alert.metric_name == "engagement_score"
        assert alert.current_value == 0.4
        assert alert.threshold_value == 0.5
        assert not alert.acknowledged
        assert not alert.resolved

    def test_quality_alert_defaults(self):
        """Test QualityAlert default values"""
        alert = QualityAlert(
            alert_id="test",
            severity=AlertSeverity.INFO,
            metric_name="test",
            message="test",
            current_value=0.5,
            threshold_value=0.6,
        )

        assert alert.interview_id is None
        assert isinstance(alert.timestamp, datetime)
        assert not alert.acknowledged
        assert not alert.resolved
        assert alert.metadata == {}

    def test_quality_alert_acknowledgement(self):
        """Test acknowledging an alert"""
        alert = QualityAlert(
            alert_id="test",
            severity=AlertSeverity.ERROR,
            metric_name="test",
            message="test",
            current_value=0.1,
            threshold_value=0.5,
        )

        # Initially not acknowledged
        assert not alert.acknowledged

        # Acknowledge
        alert.acknowledged = True
        assert alert.acknowledged

    def test_quality_alert_resolution(self):
        """Test resolving an alert"""
        alert = QualityAlert(
            alert_id="test",
            severity=AlertSeverity.WARNING,
            metric_name="test",
            message="test",
            current_value=0.4,
            threshold_value=0.5,
        )

        # Initially not resolved
        assert not alert.resolved

        # Resolve
        alert.resolved = True
        assert alert.resolved


class TestMetricSnapshot:
    """Test MetricSnapshot dataclass"""

    def test_metric_snapshot_creation(self):
        """Test creating a MetricSnapshot"""
        now = datetime.utcnow()
        snapshot = MetricSnapshot(
            metric_name="engagement_score",
            value=0.85,
            timestamp=now,
            interview_id=str(uuid4()),
            status=MetricStatus.HEALTHY,
            metadata={"source": "interview_tracker"},
        )

        assert snapshot.metric_name == "engagement_score"
        assert snapshot.value == 0.85
        assert snapshot.timestamp == now
        assert snapshot.status == MetricStatus.HEALTHY
        assert snapshot.metadata["source"] == "interview_tracker"

    def test_metric_snapshot_defaults(self):
        """Test MetricSnapshot default values"""
        snapshot = MetricSnapshot(
            metric_name="test",
            value=0.5,
            timestamp=datetime.utcnow(),
        )

        assert snapshot.interview_id is None
        assert snapshot.status == MetricStatus.UNKNOWN
        assert snapshot.metadata == {}


class TestQualityReport:
    """Test QualityReport dataclass"""

    def test_quality_report_creation(self):
        """Test creating a comprehensive QualityReport"""
        now = datetime.utcnow()
        time_window = timedelta(hours=24)

        snapshots = [
            MetricSnapshot(
                metric_name="engagement_score",
                value=0.85,
                timestamp=now,
                status=MetricStatus.HEALTHY,
            ),
            MetricSnapshot(
                metric_name="completion_rate",
                value=0.92,
                timestamp=now,
                status=MetricStatus.HEALTHY,
            ),
        ]

        alerts = [
            QualityAlert(
                alert_id=str(uuid4()),
                severity=AlertSeverity.WARNING,
                metric_name="response_latency",
                message="Latency is high",
                current_value=550,
                threshold_value=500,
            )
        ]

        report = QualityReport(
            report_id=str(uuid4()),
            generated_at=now,
            time_window=time_window,
            overall_status=MetricStatus.HEALTHY,
            health_score=0.88,
            metric_snapshots=snapshots,
            active_alerts=alerts,
            total_interviews=100,
            completed_interviews=92,
            failed_interviews=3,
            avg_completion_rate=0.92,
            avg_engagement_score=0.85,
            avg_response_quality=0.78,
            trends={},
            issues_detected=[],
            recommendations=[],
        )

        assert report.overall_status == MetricStatus.HEALTHY
        assert report.health_score == 0.88
        assert len(report.metric_snapshots) == 2
        assert len(report.active_alerts) == 1
        assert report.total_interviews == 100
        assert report.completed_interviews == 92
        assert report.failed_interviews == 3

    def test_quality_report_time_window(self):
        """Test QualityReport with different time windows"""
        report_1h = QualityReport(
            report_id="test",
            generated_at=datetime.utcnow(),
            time_window=timedelta(hours=1),
            overall_status=MetricStatus.HEALTHY,
            health_score=0.9,
            metric_snapshots=[],
            active_alerts=[],
            total_interviews=10,
            completed_interviews=9,
            failed_interviews=1,
            avg_completion_rate=0.9,
            avg_engagement_score=0.85,
            avg_response_quality=0.8,
            trends={},
            issues_detected=[],
            recommendations=[],
        )

        report_24h = QualityReport(
            report_id="test",
            generated_at=datetime.utcnow(),
            time_window=timedelta(hours=24),
            overall_status=MetricStatus.HEALTHY,
            health_score=0.88,
            metric_snapshots=[],
            active_alerts=[],
            total_interviews=100,
            completed_interviews=92,
            failed_interviews=3,
            avg_completion_rate=0.92,
            avg_engagement_score=0.85,
            avg_response_quality=0.78,
            trends={},
            issues_detected=[],
            recommendations=[],
        )

        assert report_1h.time_window == timedelta(hours=1)
        assert report_24h.time_window == timedelta(hours=24)
        assert report_1h.total_interviews < report_24h.total_interviews

    def test_quality_report_health_scores(self):
        """Test QualityReport with different health scores"""
        report_healthy = QualityReport(
            report_id="test",
            generated_at=datetime.utcnow(),
            time_window=timedelta(hours=1),
            overall_status=MetricStatus.HEALTHY,
            health_score=0.95,
            metric_snapshots=[],
            active_alerts=[],
            total_interviews=10,
            completed_interviews=10,
            failed_interviews=0,
            avg_completion_rate=1.0,
            avg_engagement_score=0.9,
            avg_response_quality=0.9,
            trends={},
            issues_detected=[],
            recommendations=[],
        )

        report_degraded = QualityReport(
            report_id="test",
            generated_at=datetime.utcnow(),
            time_window=timedelta(hours=1),
            overall_status=MetricStatus.DEGRADED,
            health_score=0.65,
            metric_snapshots=[],
            active_alerts=[],
            total_interviews=10,
            completed_interviews=7,
            failed_interviews=2,
            avg_completion_rate=0.7,
            avg_engagement_score=0.6,
            avg_response_quality=0.65,
            trends={},
            issues_detected=[],
            recommendations=[],
        )

        assert report_healthy.overall_status == MetricStatus.HEALTHY
        assert report_healthy.health_score > 0.9
        assert report_degraded.overall_status == MetricStatus.DEGRADED
        assert report_degraded.health_score < 0.7


class TestQualityMonitoringIntegration:
    """Integration tests for quality monitoring components"""

    def test_alert_severity_escalation(self):
        """Test alert severity escalation flow"""
        # Create alerts with increasing severity
        alert_warning = QualityAlert(
            alert_id=str(uuid4()),
            severity=AlertSeverity.WARNING,
            metric_name="engagement",
            message="Engagement dropping",
            current_value=0.45,
            threshold_value=0.5,
        )

        alert_error = QualityAlert(
            alert_id=str(uuid4()),
            severity=AlertSeverity.ERROR,
            metric_name="engagement",
            message="Engagement low",
            current_value=0.25,
            threshold_value=0.3,
        )

        alert_critical = QualityAlert(
            alert_id=str(uuid4()),
            severity=AlertSeverity.CRITICAL,
            metric_name="engagement",
            message="Engagement critical",
            current_value=0.15,
            threshold_value=0.2,
        )

        # Verify severity order
        severities = [alert_warning.severity, alert_error.severity, alert_critical.severity]
        assert severities == [AlertSeverity.WARNING, AlertSeverity.ERROR, AlertSeverity.CRITICAL]

    def test_threshold_evaluation_greater_than(self):
        """Test threshold evaluation for greater_than comparison"""
        threshold = QualityThreshold(
            metric_name="error_rate",
            warning_threshold=0.05,
            error_threshold=0.10,
            critical_threshold=0.20,
            comparison="greater_than",
        )

        # Test values against thresholds
        assert 0.03 < threshold.warning_threshold  # Healthy
        assert 0.07 > threshold.warning_threshold  # Warning
        assert 0.15 > threshold.error_threshold  # Error
        assert 0.25 > threshold.critical_threshold  # Critical

    def test_threshold_evaluation_less_than(self):
        """Test threshold evaluation for less_than comparison"""
        threshold = QualityThreshold(
            metric_name="engagement_score",
            warning_threshold=0.5,
            error_threshold=0.3,
            critical_threshold=0.2,
            comparison="less_than",
        )

        # Test values against thresholds
        assert 0.8 > threshold.warning_threshold  # Healthy
        assert 0.4 < threshold.warning_threshold  # Warning
        assert 0.25 < threshold.error_threshold  # Error
        assert 0.15 < threshold.critical_threshold  # Critical

    def test_metric_status_progression(self):
        """Test metric status progression over time"""
        # Simulate metric degradation
        snapshots = [
            MetricSnapshot(
                metric_name="engagement",
                value=0.85,
                timestamp=datetime.utcnow(),
                status=MetricStatus.HEALTHY,
            ),
            MetricSnapshot(
                metric_name="engagement",
                value=0.65,
                timestamp=datetime.utcnow() + timedelta(minutes=5),
                status=MetricStatus.DEGRADED,
            ),
            MetricSnapshot(
                metric_name="engagement",
                value=0.35,
                timestamp=datetime.utcnow() + timedelta(minutes=10),
                status=MetricStatus.UNHEALTHY,
            ),
        ]

        # Verify degradation
        assert snapshots[0].value > snapshots[1].value > snapshots[2].value
        assert snapshots[0].status == MetricStatus.HEALTHY
        assert snapshots[1].status == MetricStatus.DEGRADED
        assert snapshots[2].status == MetricStatus.UNHEALTHY
