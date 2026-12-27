"""Pydantic v2 schemas — request/response validation for PrivacyScope AI."""

from datetime import datetime
from typing import Any, Dict, List, Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator


def _uuid_to_str(v: Any) -> Optional[str]:
    if v is None:
        return None
    if isinstance(v, UUID):
        return str(v)
    return str(v)


# ---------------------------------------------------------------------------
# Auth
# ---------------------------------------------------------------------------
class Token(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class TokenRefresh(BaseModel):
    refresh_token: str


class UserRegister(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8)
    full_name: Optional[str] = None


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    email: str
    full_name: Optional[str] = None
    is_active: bool
    created_at: datetime

    @field_validator("id", mode="before")
    @classmethod
    def coerce_id(cls, v: Any) -> str:
        return str(v)


# ---------------------------------------------------------------------------
# Devices
# ---------------------------------------------------------------------------
class DeviceRegister(BaseModel):
    device_id: str = Field(min_length=2, max_length=255)
    device_name: Optional[str] = None
    os_version: Optional[str] = None
    sdk_version: Optional[int] = None
    manufacturer: Optional[str] = None
    model: Optional[str] = None


class DeviceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    device_id: str
    device_name: Optional[str] = None
    os_version: Optional[str] = None
    sdk_version: Optional[int] = None
    manufacturer: Optional[str] = None
    model: Optional[str] = None
    is_active: bool
    registered_at: datetime
    last_seen_at: Optional[datetime] = None

    @field_validator("id", mode="before")
    @classmethod
    def coerce_id(cls, v: Any) -> str:
        return str(v)


# ---------------------------------------------------------------------------
# Scans (Android scanner can submit full discovered apps & permissions!)
# ---------------------------------------------------------------------------
class ScannedPermissionPayload(BaseModel):
    permission_name: str
    is_granted: bool = False
    is_sensitive: Optional[bool] = None
    permission_group: Optional[str] = None


class ScannedAppPayload(BaseModel):
    package_name: str
    app_name: Optional[str] = None
    developer: Optional[str] = None
    category: Optional[str] = None
    version_code: Optional[int] = None
    version_name: Optional[str] = None
    permissions: List[ScannedPermissionPayload] = Field(default_factory=list)


class ScanCreate(BaseModel):
    device_id: str
    scan_type: str = "full"
    apps: List[ScannedAppPayload] = Field(default_factory=list)
    metadata: Optional[Dict[str, Any]] = None


class ScanOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    device_id: str
    scan_type: str
    apps_found: int
    sensitive_permissions: int
    risk_score: Optional[float] = None
    scan_metadata: Optional[Dict[str, Any]] = None
    created_at: datetime

    @field_validator("id", "device_id", mode="before")
    @classmethod
    def coerce_ids(cls, v: Any) -> str:
        return str(v)


class ScanReportOut(BaseModel):
    scan_id: str
    risk_score: float
    risk_category: str
    apps_found: int = 0
    sensitive_permissions: int = 0
    findings: List[Dict[str, Any]] = Field(default_factory=list)
    recommendations: List[str] = Field(default_factory=list)
    generated_at: datetime


# ---------------------------------------------------------------------------
# Apps
# ---------------------------------------------------------------------------
class AppCreate(BaseModel):
    package_name: str = Field(min_length=2, max_length=255)
    app_name: Optional[str] = None
    developer: Optional[str] = None
    category: Optional[str] = None
    version_code: Optional[int] = None
    version_name: Optional[str] = None
    is_installed: bool = False
    privacy_policy_url: Optional[str] = None
    data_collected: Optional[List[str]] = None
    data_shared: Optional[List[str]] = None
    trackers_detected: Optional[List[str]] = None
    ai_training_disclosed: bool = False


class AppOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    package_name: str
    app_name: Optional[str] = None
    developer: Optional[str] = None
    category: Optional[str] = None
    version_code: Optional[int] = None
    version_name: Optional[str] = None
    is_installed: bool
    privacy_policy_url: Optional[str] = None
    data_collected: Optional[List[str]] = None
    data_shared: Optional[List[str]] = None
    trackers_detected: Optional[List[str]] = None
    ai_training_disclosed: bool = False
    risk_score: Optional[float] = None
    created_at: datetime

    @field_validator("id", mode="before")
    @classmethod
    def coerce_id(cls, v: Any) -> str:
        return str(v)


# ---------------------------------------------------------------------------
# Permissions
# ---------------------------------------------------------------------------
class PermissionAnalyze(BaseModel):
    package_name: str
    permissions: List[str]
    granted_permissions: List[str] = Field(default_factory=list)


class PermissionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    permission_name: str
    permission_group: Optional[str] = None
    is_sensitive: bool
    is_granted: bool
    is_runtime: bool
    description: Optional[str] = None

    @field_validator("id", mode="before")
    @classmethod
    def coerce_id(cls, v: Any) -> str:
        return str(v)


# ---------------------------------------------------------------------------
# AI / Intelligence
# ---------------------------------------------------------------------------
class PolicyAnalysisRequest(BaseModel):
    policy_url: Optional[str] = None
    policy_text: Optional[str] = None
    app_id: Optional[str] = None


class DataCategoryExtraction(BaseModel):
    policy_text: str = Field(min_length=5)
    source_reference: Optional[str] = None


class PrivacySummaryRequest(BaseModel):
    policy_url: Optional[str] = None
    policy_text: Optional[str] = None


class PrivacyQuestionRequest(BaseModel):
    question: str = Field(min_length=3)
    policy_text: Optional[str] = None
    app_id: Optional[str] = None


class AppCompareRequest(BaseModel):
    app_ids: List[str] = Field(min_length=2)


class IntelligenceAnalyzeRequest(BaseModel):
    app_id: str
    policy_url: Optional[str] = None
    policy_text: Optional[str] = None


# ---------------------------------------------------------------------------
# Risk
# ---------------------------------------------------------------------------
class RiskAssess(BaseModel):
    app_id: str


class RiskOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    app_id: str
    score: float
    category: str
    evidence_coverage: Optional[float] = None
    confidence_level: Optional[float] = None
    finding_breakdown: Optional[Dict[str, Any]] = None
    explanation: Optional[str] = None
    created_at: datetime

    @field_validator("id", "app_id", mode="before")
    @classmethod
    def coerce_ids(cls, v: Any) -> str:
        return str(v)


# ---------------------------------------------------------------------------
# Monitoring
# ---------------------------------------------------------------------------
class MonitoringSessionCreate(BaseModel):
    device_id: str
    metadata: Optional[Dict[str, Any]] = None


class MonitoringSessionStop(BaseModel):
    session_id: str


class MonitoringEventCreate(BaseModel):
    session_id: str
    destination: Optional[str] = None
    domain: Optional[str] = None
    ip_address: Optional[str] = None
    port: Optional[int] = None
    protocol: Optional[str] = "TCP"
    bytes_sent: Optional[int] = 0
    bytes_received: Optional[int] = 0
    app_attribution: Optional[str] = None
    attribution_confidence: Optional[float] = None


# ---------------------------------------------------------------------------
# Reports
# ---------------------------------------------------------------------------
class ReportGenerate(BaseModel):
    app_id: Optional[str] = None
    scan_id: Optional[str] = None
    report_type: str = "privacy"
    title: Optional[str] = None
