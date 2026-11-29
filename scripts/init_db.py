"""建表与初始化数据。

用法：
    python scripts/init_db.py            # 建表，缺什么补什么
    python scripts/init_db.py --seed     # 建表并写入基础数据
    python scripts/init_db.py --reset    # 删表重建（会清空数据、向量库与对话检查点）
"""

import argparse
import sys
from datetime import date, timedelta
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from sqlalchemy import select, text  # noqa: E402

from app.common.models import Base  # noqa: E402
from app.core.config import settings  # noqa: E402
from app.core.loop import run_async  # noqa: E402
from app.core.security import hash_password  # noqa: E402
from app.infra.database import AsyncSessionFactory, engine  # noqa: E402

# 导入所有模型，保证 metadata 完整
from app.modules.ai.models import ChatThread  # noqa: F401,E402
from app.modules.appointment.models import Appointment  # noqa: F401,E402
from app.modules.auth.models import Role, User  # noqa: E402
from app.modules.billing.models import Bill  # noqa: F401,E402
from app.modules.catalog.models import Department, Doctor, Schedule  # noqa: E402
from app.modules.encounter.models import Encounter  # noqa: F401,E402
from app.modules.knowledge.models import KnowledgeDoc  # noqa: E402
from app.modules.lab.models import LabOrder, LabReport  # noqa: F401,E402
from app.modules.monitor.models import AiCallLog, RagLog  # noqa: F401,E402
from app.modules.patient.models import PatientProfile  # noqa: F401,E402
from app.modules.pharmacy.models import Drug, Prescription, PrescriptionItem  # noqa: F401,E402
from app.rag.models import ParentChunk  # noqa: F401,E402

DEPARTMENTS = [
    ("内科", "NK", "感冒发热、咳嗽、高血压、糖尿病等内科常见病", "门诊楼 2 层东区"),
    ("外科", "WK", "外伤处理、清创缝合、体表肿物、疝气手术", "门诊楼 2 层西区"),
    ("儿科", "EK", "14 岁以下儿童常见病、发热、腹泻、呼吸道感染", "门诊楼 1 层儿科诊区"),
    ("妇产科", "FCK", "妇科炎症、月经不调、孕期检查", "门诊楼 3 层"),
    ("骨科", "GK", "骨折、颈椎腰椎疼痛、关节损伤", "门诊楼 2 层北区"),
    ("皮肤科", "PFK", "湿疹、荨麻疹、痤疮、真菌感染", "门诊楼 1 层西区"),
    ("眼科", "YK", "结膜炎、屈光不正、眼外伤", "门诊楼 4 层"),
    ("耳鼻喉科", "EBH", "鼻炎、咽炎、中耳炎、扁桃体炎", "门诊楼 4 层"),
]

DOCTORS = [
    ("doctor01", "李建国", "内科", "主任医师", "高血压、糖尿病、慢性咳嗽", 50),
    ("doctor02", "王雪", "儿科", "副主任医师", "小儿呼吸道感染、腹泻、发热待查", 30),
    ("doctor03", "陈志远", "外科", "主治医师", "外伤清创、体表肿物切除", 20),
    ("doctor04", "刘婧", "妇产科", "副主任医师", "妇科炎症、孕期保健", 30),
    ("doctor05", "赵鹏", "骨科", "主治医师", "骨折复位、颈肩腰腿痛", 20),
    ("doctor06", "孙雅", "皮肤科", "主治医师", "湿疹、荨麻疹、痤疮", 15),
]

STAFF = [
    ("admin", "Admin@123", "系统管理员", Role.ADMIN),
    ("patient01", "Patient@123", "张伟", Role.PATIENT),
    ("patient02", "Patient@123", "李敏", Role.PATIENT),
    ("lab01", "Lab@123", "周敏", Role.LAB),
    ("cashier01", "Cashier@123", "吴芳", Role.CASHIER),
    ("pharmacist01", "Pharm@123", "郑海", Role.PHARMACIST),
]

DRUGS = [
    ("布洛芬缓释胶囊", "0.3g*20粒", "盒", 18.50, 200, "解热镇痛", "口服，一次1粒，一日2次"),
    ("对乙酰氨基酚片", "0.5g*12片", "盒", 8.00, 300, "解热镇痛", "口服，一次1片，间隔4-6小时"),
    ("阿莫西林胶囊", "0.25g*24粒", "盒", 15.80, 150, "抗生素", "口服，一次2粒，一日3次"),
    ("头孢克洛干混悬剂", "0.125g*6袋", "盒", 26.00, 120, "抗生素", "温水冲服，按体重给药"),
    ("氯雷他定片", "10mg*6片", "盒", 12.50, 180, "抗过敏", "口服，一次1片，一日1次"),
    ("蒙脱石散", "3g*10袋", "盒", 16.00, 160, "止泻", "温水冲服，一次1袋，一日3次"),
    ("奥美拉唑肠溶胶囊", "20mg*14粒", "盒", 21.00, 140, "抑酸护胃", "口服，一次1粒，一日1次，早餐前"),
    ("硝苯地平控释片", "30mg*7片", "盒", 32.00, 100, "降压", "口服，一次1片，一日1次"),
    ("二甲双胍片", "0.5g*20片", "盒", 13.20, 130, "降糖", "口服，一次1片，一日2-3次，餐后"),
    ("连花清瘟胶囊", "0.35g*24粒", "盒", 24.80, 90, "中成药", "口服，一次4粒，一日3次"),
    ("生理盐水", "500ml", "瓶", 5.50, 400, "补液", "静脉滴注，遵医嘱"),
    ("炉甘石洗剂", "100ml", "瓶", 9.80, 110, "外用止痒", "外用，涂患处，一日2-3次"),
]


async def seed(session) -> None:
    existing = await session.scalar(select(User).limit(1))
    if existing:
        print("数据库已有数据，跳过初始化")
        return

    print("写入账号…")
    for username, password, full_name, role in STAFF:
        session.add(
            User(username=username, hashed_password=hash_password(password), full_name=full_name, role=role.value)
        )
    for username, full_name, _, _, _, _ in DOCTORS:
        session.add(
            User(username=username, hashed_password=hash_password("Doctor@123"), full_name=full_name, role="doctor")
        )
    await session.flush()

    print("写入科室…")
    dept_map: dict[str, Department] = {}
    for name, code, description, location in DEPARTMENTS:
        department = Department(name=name, code=code, description=description, location=location)
        session.add(department)
        dept_map[name] = department
    await session.flush()

    print("写入医生与排班…")
    users = {user.username: user for user in await session.scalars(select(User))}
    doctors = []
    for username, _, dept_name, title, specialty, fee in DOCTORS:
        doctor = Doctor(
            user_id=users[username].id,
            department_id=dept_map[dept_name].id,
            title=title,
            specialty=specialty,
            intro=f"{dept_name}{title}，长期从事{specialty}的诊疗工作。",
            reg_fee=fee,
        )
        session.add(doctor)
        doctors.append(doctor)
    await session.flush()

    start = date.today()
    for doctor in doctors:
        for offset in range(7):
            for period in ("am", "pm"):
                session.add(
                    Schedule(
                        doctor_id=doctor.id,
                        work_date=start + timedelta(days=offset),
                        period=period,
                        total_slots=20,
                    )
                )

    print("写入药品…")
    for name, spec, unit, price, stock, category, note in DRUGS:
        session.add(
            Drug(name=name, spec=spec, unit=unit, price=price, stock=stock, category=category, usage_note=note)
        )

    print("写入知识库文档…")
    knowledge_dir = PROJECT_ROOT / "data" / "knowledge"
    if knowledge_dir.exists():
        for path in sorted(knowledge_dir.glob("*.md")):
            content = path.read_text(encoding="utf-8")
            category = "检验参考" if "检验" in path.stem else "诊疗指南"
            session.add(
                KnowledgeDoc(
                    title=path.stem,
                    category=category,
                    file_name=path.name,
                    content=content,
                    status="pending",
                )
            )

    await session.commit()
    print("基础数据写入完成")
    print("账号：admin/Admin@123、patient01/Patient@123、doctor01/Doctor@123、lab01/Lab@123")


CHECKPOINT_TABLES = (
    "checkpoint_writes",
    "checkpoint_blobs",
    "checkpoints",
    "checkpoint_migrations",
)


def drop_vector_collection() -> None:
    """清空向量集合。父块随主表一起重建，残留向量会指向已不存在的 parent_id。"""
    from pymilvus import MilvusClient

    client = None
    try:
        client = MilvusClient(uri=settings.milvus.uri)
        if client.has_collection(settings.milvus.collection):
            client.drop_collection(settings.milvus.collection)
            print(f"已删除向量集合 {settings.milvus.collection}")
    except Exception as exc:
        print(f"跳过向量集合清理：{exc}")
    finally:
        if client is not None:
            client.close()


async def main(reset: bool, seed_data: bool) -> None:
    if reset:
        print("删除旧表…")
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.drop_all)
            # 会话检查点由 langgraph 自行建表，不在 metadata 内，单独清掉
            for table in CHECKPOINT_TABLES:
                await conn.execute(text(f"DROP TABLE IF EXISTS {table} CASCADE"))
        drop_vector_collection()

    print("创建表结构…")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    if seed_data:
        async with AsyncSessionFactory() as session:
            await seed(session)

    await engine.dispose()
    print(f"完成，数据库 {settings.db.host}/{settings.db.name}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--seed", action="store_true", help="写入基础数据")
    parser.add_argument("--reset", action="store_true", help="删表重建")
    args = parser.parse_args()
    run_async(main(args.reset, args.seed))
