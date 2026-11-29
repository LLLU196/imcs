from datetime import date, timedelta

from langchain.tools import tool
from langchain_core.runnables import RunnableConfig
from sqlalchemy import select

from app.infra.database import AsyncSessionFactory
from app.modules.appointment.models import Appointment
from app.modules.catalog.models import Department, Doctor, Schedule
from app.modules.lab.models import LabReport


@tool
async def list_departments() -> str:
    """查询医院所有开放科室的名称、位置和简介，分诊时先调用它了解科室范围。"""
    async with AsyncSessionFactory() as session:
        rows = await session.scalars(select(Department).where(Department.is_active.is_(True)))
        departments = list(rows)
    if not departments:
        return "暂无科室信息"
    return "\n".join(
        f"{item.id}. {item.name}（{item.location or '门诊楼'}）：{(item.description or '')[:60]}"
        for item in departments
    )


@tool
async def list_doctors(department_id: int) -> str:
    """查询指定科室的在职医生，返回医生姓名、职称、擅长方向。department_id 来自科室查询结果。"""
    async with AsyncSessionFactory() as session:
        result = await session.execute(
            select(Doctor, Doctor.user_id)
            .where(Doctor.department_id == department_id, Doctor.is_active.is_(True))
        )
        rows = result.all()
        if not rows:
            return "该科室暂无出诊医生"

        from app.modules.auth.models import User

        users = await session.scalars(select(User).where(User.id.in_([doctor.user_id for doctor, _ in rows])))
        name_map = {user.id: user.full_name for user in users}

    return "\n".join(
        f"{doctor.id}. {name_map.get(doctor.user_id, '')} {doctor.title}，擅长：{doctor.specialty or '常见病诊治'}，挂号费 {doctor.reg_fee} 元"
        for doctor, _ in rows
    )


@tool
async def available_schedules(department_id: int | None = None, doctor_id: int | None = None, days: int = 3) -> str:
    """查询近几天可预约的号源，返回号源 id、日期、上下午、剩余号数。挂号前必须先查号源。"""
    start = date.today()
    end = start + timedelta(days=max(days, 1))
    async with AsyncSessionFactory() as session:
        stmt = (
            select(Schedule, Doctor)
            .join(Doctor, Doctor.id == Schedule.doctor_id)
            .where(
                Schedule.work_date >= start,
                Schedule.work_date <= end,
                Schedule.booked_slots < Schedule.total_slots,
                Schedule.status == "open",
            )
            .order_by(Schedule.work_date, Schedule.period)
            .limit(20)
        )
        if department_id:
            stmt = stmt.where(Doctor.department_id == department_id)
        if doctor_id:
            stmt = stmt.where(Doctor.id == doctor_id)

        rows = (await session.execute(stmt)).all()
        if not rows:
            return "该时间段暂无可预约号源"

        from app.modules.auth.models import User

        users = await session.scalars(
            select(User).where(User.id.in_([doctor.user_id for _, doctor in rows]))
        )
        name_map = {user.id: user.full_name for user in users}

    return "\n".join(
        f"号源 {schedule.id}：{schedule.work_date} {'上午' if schedule.period == 'am' else '下午'}，"
        f"{name_map.get(doctor.user_id, '')} {doctor.title}，剩余 {schedule.total_slots - schedule.booked_slots} 个"
        for schedule, doctor in rows
    )


@tool
async def my_appointments(config: RunnableConfig) -> str:
    """查询当前患者近期的预约记录与就诊状态。"""
    patient_id = (config.get("configurable") or {}).get("patient_id")
    if not patient_id:
        return "未获取到患者身份，无法查询预约"
    async with AsyncSessionFactory() as session:
        rows = await session.scalars(
            select(Appointment)
            .where(Appointment.patient_id == patient_id)
            .order_by(Appointment.id.desc())
            .limit(5)
        )
        appointments = list(rows)
    if not appointments:
        return "暂无预约记录"
    return "\n".join(
        f"{item.appointment_no}：{item.visit_date} {'上午' if item.period == 'am' else '下午'}，"
        f"排队号 {item.queue_no}，状态 {item.status}"
        for item in appointments
    )


@tool
async def my_lab_reports(config: RunnableConfig) -> str:
    """查询当前患者最近的检查报告及结论。"""
    patient_id = (config.get("configurable") or {}).get("patient_id")
    if not patient_id:
        return "未获取到患者身份，无法查询报告"
    async with AsyncSessionFactory() as session:
        rows = await session.scalars(
            select(LabReport).where(LabReport.patient_id == patient_id).order_by(LabReport.id.desc()).limit(3)
        )
        reports = list(rows)
    if not reports:
        return "暂无检查报告"
    return "\n".join(
        f"报告 {item.report_no}（{item.category}）：结论 {item.conclusion or '未见明显异常'}"
        for item in reports
    )
