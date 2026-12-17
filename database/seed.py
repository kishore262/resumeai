"""Seed MongoDB with the reference datasets and sample accounts.

Usage (from resume-analyzer/backend with the virtualenv active):
    python ../database/seed.py            # datasets + sample accounts
    python ../database/seed.py --demo     # also analyse the sample resumes for the sample students
    python ../database/seed.py --reset    # drop the database first

Reference data (skills taxonomy, job roles, learning resources) is upserted, so the
script is safe to run repeatedly. Sample-account passwords come from backend/.env
(SEED_ADMIN_PASSWORD / SEED_STUDENT_PASSWORD).
"""
import argparse
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BACKEND = ROOT.parent / "backend"
sys.path.insert(0, str(BACKEND))

from app import create_app  # noqa: E402
from app.extensions import get_db  # noqa: E402
from app.services import file_store  # noqa: E402
from app.services.analyzer import analyze_resume  # noqa: E402
from app.services.text_extractor import extract_text  # noqa: E402
from app.utils.auth import hash_password  # noqa: E402

SAMPLE_USERS = [
    {"name": "Admin User", "email": "admin@resumeai.test", "role": "admin", "profile": {}},
    {"name": "Priya Sharma", "email": "priya.sharma@student.test", "role": "student", "resume": "priya_sharma_data_science.pdf",
     "profile": {"college": "Sunrise Institute of Technology", "degree": "B.Tech", "branch": "Computer Science", "graduation_year": "2025", "target_role": "data-scientist", "location": "Pune"}},
    {"name": "Arjun Mehta", "email": "arjun.mehta@student.test", "role": "student", "resume": "arjun_mehta_full_stack.docx",
     "profile": {"college": "Riverside College of Engineering", "degree": "B.E.", "branch": "Information Technology", "graduation_year": "2025", "location": "Bengaluru"}},
    {"name": "Rahul Verma", "email": "rahul.verma@student.test", "role": "student", "resume": "rahul_verma_java_backend.pdf",
     "profile": {"college": "Lakeview University", "degree": "MCA", "graduation_year": "2025", "target_role": "java-developer", "location": "Hyderabad"}},
    {"name": "Lakshmi Rao", "email": "lakshmi.rao@faculty.test", "role": "student", "resume": "lakshmi_rao_ece_faculty.pdf",
     "profile": {"college": "Sunrise Institute of Technology", "degree": "M.Tech", "branch": "ECE", "location": "Hyderabad"}},
    {"name": "Sneha Iyer", "email": "sneha.iyer@student.test", "role": "student", "profile": {"college": "Sunrise Institute of Technology", "degree": "B.Tech", "graduation_year": "2026"}},
]


def slugify(title):
    import re

    return re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")


def load(name):
    return json.loads((ROOT / "seed_data" / name).read_text(encoding="utf-8"))


def seed_reference(db):
    now = datetime.now(timezone.utc)
    for s in load("skills.json"):
        s.setdefault("strict", False)
        db.skills.update_one({"name": s["name"]}, {"$set": {**s, "updated_at": now}}, upsert=True)
    for r in load("job_roles.json"):
        r["slug"] = slugify(r["title"])
        db.job_roles.update_one({"slug": r["slug"]}, {"$set": {**r, "active": True, "updated_at": now}, "$setOnInsert": {"created_at": now}}, upsert=True)
    for lr in load("learning_resources.json"):
        db.learning_resources.update_one({"skill": lr["skill"]}, {"$set": lr}, upsert=True)
    print(f"  skills: {db.skills.count_documents({})}, job roles: {db.job_roles.count_documents({})}, learning resources: {db.learning_resources.count_documents({})}")


def seed_users(db):
    admin_pw = os.getenv("SEED_ADMIN_PASSWORD", "Admin@12345")
    student_pw = os.getenv("SEED_STUDENT_PASSWORD", "Student@123")
    now = datetime.now(timezone.utc)
    users = {}
    for u in SAMPLE_USERS:
        doc = {
            "name": u["name"], "email": u["email"], "role": u["role"], "profile": u["profile"], "is_active": True,
            "password_hash": hash_password(admin_pw if u["role"] == "admin" else student_pw),
        }
        db.users.update_one({"email": u["email"]}, {"$set": doc, "$setOnInsert": {"created_at": now, "last_login": None}}, upsert=True)
        users[u["email"]] = db.users.find_one({"email": u["email"]})
        print(f"  {u['role']:7s} {u['email']}")
    return users


def seed_demo(app, db, users):
    """Run the real upload + analysis pipeline on the sample resumes."""
    sample_dir = ROOT / "sample_resumes"
    for u in SAMPLE_USERS:
        if not u.get("resume"):
            continue
        user = users[u["email"]]
        if db.resumes.count_documents({"user_id": user["_id"]}):
            print(f"  {u['email']} already has resumes - skipped")
            continue
        path = sample_dir / u["resume"]
        if not path.exists():
            print(f"  missing {path.name}; run sample_resumes/generate_samples.py first")
            continue
        data = path.read_bytes()
        file_type, text = extract_text(path.name, data)
        file_id = file_store.save_file(db, user["_id"], path.name, file_type, data)
        resume = {"user_id": user["_id"], "filename": path.name, "file_type": file_type, "file_size": len(data), "file_id": file_id, "text": text, "uploaded_at": datetime.now(timezone.utc)}
        resume["_id"] = db.resumes.insert_one(resume).inserted_id
        analysis = analyze_resume(db, user, resume)
        db.analyses.insert_one(analysis)
        db.activity_logs.insert_one({"user_id": user["_id"], "user_name": user["name"], "action": "resume_analyzed", "details": {"filename": path.name, "score": analysis["score"]["total"], "seeded": True}, "created_at": datetime.now(timezone.utc)})
        print(f"  analysed {path.name}: score {analysis['score']['total']}, top role {analysis['recommendations'][0]['title']}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--demo", action="store_true", help="analyse sample resumes for sample students")
    parser.add_argument("--reset", action="store_true", help="drop the database before seeding")
    args = parser.parse_args()

    app = create_app()
    with app.app_context():
        db = get_db()
        if args.reset:
            db.client.drop_database(db.name)
            from app.extensions import init_db

            init_db(app)
            db = app.extensions["mongo_db"]
            print(f"Dropped database '{db.name}'")
        print("Seeding reference data...")
        seed_reference(db)
        print("Seeding sample accounts...")
        users = seed_users(db)
        if args.demo:
            print("Analysing sample resumes...")
            seed_demo(app, db, users)
    print("Done.")


if __name__ == "__main__":
    main()
