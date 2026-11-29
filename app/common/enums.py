from enum import StrEnum


class Period(StrEnum):
    AM = "am"
    PM = "pm"


class ScheduleStatus(StrEnum):
    OPEN = "open"
    FULL = "full"
    CLOSED = "closed"


class AppointmentStatus(StrEnum):
    WAITING = "waiting"
    CONSULTING = "consulting"
    FINISHED = "finished"
    CANCELLED = "cancelled"


class AppointmentSource(StrEnum):
    SELF = "self"
    AI_TRIAGE = "ai_triage"


class EncounterStatus(StrEnum):
    DRAFT = "draft"
    SUBMITTED = "submitted"


class LabOrderStatus(StrEnum):
    PENDING = "pending"
    SAMPLED = "sampled"
    REPORTED = "reported"


class ReportStatus(StrEnum):
    PENDING = "pending"
    SUBMITTED = "submitted"
    INTERPRETED = "interpreted"
    FAILED = "failed"


class PrescriptionStatus(StrEnum):
    PENDING_PAYMENT = "pending_payment"
    PAID = "paid"
    DISPENSED = "dispensed"
    CANCELLED = "cancelled"


class BillCategory(StrEnum):
    REGISTRATION = "registration"
    TREATMENT = "treatment"
    LAB = "lab"
    DRUG = "drug"


class BillStatus(StrEnum):
    UNPAID = "unpaid"
    PAID = "paid"
    REFUNDED = "refunded"


class DocStatus(StrEnum):
    PENDING = "pending"
    PROCESSING = "processing"
    READY = "ready"
    FAILED = "failed"


STATUS_LABELS: dict[str, dict[str, str]] = {
    "appointment": {
        "waiting": "待就诊",
        "consulting": "就诊中",
        "finished": "已完成",
        "cancelled": "已取消",
    },
    "bill": {"unpaid": "待缴费", "paid": "已缴费", "refunded": "已退费"},
    "prescription": {
        "pending_payment": "待缴费",
        "paid": "待取药",
        "dispensed": "已发药",
        "cancelled": "已作废",
    },
    "report": {"pending": "待出具", "submitted": "已出具", "interpreted": "已解读", "failed": "解读失败"},
    "lab_order": {"pending": "待采样", "sampled": "已采样", "reported": "已出报告"},
    "doc": {"pending": "待处理", "processing": "处理中", "ready": "已入库", "failed": "处理失败"},
}
