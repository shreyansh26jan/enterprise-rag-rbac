
import os
from urllib.parse import urlparse

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.models.rbac import User, Role, Permission
from app.models.business import Employee, Project, Expense


def seed_supabase():
    database_url = os.getenv("SUPABASE_DATABASE_URL")

    if not database_url:
        raise RuntimeError("SUPABASE_DATABASE_URL is not configured.")

    parsed_url = urlparse(database_url)

    # Safety guard: refuse to run against the local database.
    if (
        not parsed_url.hostname
        or not parsed_url.hostname.endswith(".pooler.supabase.com")
        or parsed_url.path.lstrip("/") != "postgres"
    ):
        raise RuntimeError(
            "Safety check failed. Expected the Supabase Session Pooler."
        )

    database_url = database_url.replace(
        "postgresql://",
        "postgresql+psycopg2://",
        1,
    )

    engine = create_engine(database_url, pool_pre_ping=True)
    SupabaseSession = sessionmaker(
        autocommit=False,
        autoflush=False,
        bind=engine,
    )

    db = SupabaseSession()

    try:
        # 1. Permissions
        permission_names = [
            "document:read",
            "document:search",
            "document:upload",
            "document:delete",
            "document:manage_access",
            "business:employee:read",
            "business:project:read",
            "business:project:budget",
            "business:expense:read",
        ]

        permissions = {}

        for name in permission_names:
            permission = (
                db.query(Permission)
                .filter(Permission.name == name)
                .first()
            )

            if not permission:
                permission = Permission(name=name)
                db.add(permission)

            permissions[name] = permission

        db.flush()

        # 2. Roles
        role_names = [
            "admin",
            "hr_manager",
            "engineer",
            "employee",
        ]

        roles = {}

        for name in role_names:
            role = (
                db.query(Role)
                .filter(Role.name == name)
                .first()
            )

            if not role:
                role = Role(name=name)
                db.add(role)

            roles[name] = role

        db.flush()

        # 3. Role permissions
        roles["admin"].permissions = list(permissions.values())

        roles["hr_manager"].permissions = [
            permissions["document:read"],
            permissions["document:search"],
            permissions["document:upload"],
            permissions["business:employee:read"],
            permissions["business:project:read"],
        ]

        roles["engineer"].permissions = [
            permissions["document:read"],
            permissions["document:search"],
            permissions["business:employee:read"],
            permissions["business:project:read"],
        ]

        roles["employee"].permissions = [
            permissions["document:read"],
            permissions["document:search"],
            permissions["business:project:read"],
        ]

        # 4. Users and role assignments
        users_data = [
            ("anjali", "anjali@company.com", "hr_manager"),
            ("shreyansh", "shreyansh@company.com", "engineer"),
            ("raj", "raj@company.com", "employee"),
            ("admin", "admin@company.com", "admin"),
        ]

        for username, email, role_name in users_data:
            user = (
                db.query(User)
                .filter(User.username == username)
                .first()
            )

            if not user:
                user = User(
                    username=username,
                    email=email,
                    is_active=True,
                )
                db.add(user)

            user.roles = [roles[role_name]]

        db.flush()

        # 5. Synthetic employee records
        employees_data = [
            (
                "Aarav Sharma",
                "Engineering",
                "Software Engineer",
                "Bangalore",
                1200000.0,
                True,
            ),
            (
                "Priya Mehta",
                "Engineering",
                "Senior Software Engineer",
                "Bangalore",
                1800000.0,
                True,
            ),
            (
                "Rahul Verma",
                "Human Resources",
                "HR Manager",
                "Delhi",
                1500000.0,
                True,
            ),
            (
                "Neha Singh",
                "Finance",
                "Financial Analyst",
                "Mumbai",
                1100000.0,
                True,
            ),
            (
                "Vikram Rao",
                "Engineering",
                "Engineering Manager",
                "Hyderabad",
                2200000.0,
                True,
            ),
        ]

        for name, department, role, location, salary, is_active in employees_data:
            employee = (
                db.query(Employee)
                .filter(Employee.name == name)
                .first()
            )

            if not employee:
                db.add(
                    Employee(
                        name=name,
                        department=department,
                        role=role,
                        location=location,
                        salary=salary,
                        is_active=is_active,
                    )
                )

        db.flush()

        # 6. Synthetic project records
        projects_data = [
            (
                "Enterprise RAG Platform",
                "Engineering",
                "active",
                5000000.0,
            ),
            (
                "HR Automation System",
                "Human Resources",
                "active",
                2000000.0,
            ),
            (
                "Financial Analytics Platform",
                "Finance",
                "completed",
                3500000.0,
            ),
        ]

        for name, department, status, budget in projects_data:
            project = (
                db.query(Project)
                .filter(Project.name == name)
                .first()
            )

            if not project:
                db.add(
                    Project(
                        name=name,
                        department=department,
                        status=status,
                        budget=budget,
                    )
                )

        db.commit()

        print("Supabase seed completed successfully.")
        print("Roles:", db.query(Role).count())
        print("Permissions:", db.query(Permission).count())
        print("Users:", db.query(User).count())
        print("Employees:", db.query(Employee).count())
        print("Projects:", db.query(Project).count())

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()
        engine.dispose()


if __name__ == "__main__":
    seed_supabase()
