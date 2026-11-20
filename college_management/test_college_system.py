import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

import models
from database import Base, get_db
from main import app

SQLALCHEMY_DATABASE_URL = "sqlite:///./test.db"

engine = create_engine(
    SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False}
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base.metadata.create_all(bind=engine)


def override_get_db():
    try:
        db = TestingSessionLocal()
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db

client = TestClient(app)


@pytest.fixture(autouse=True)
def reset_db():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield


class TestDepartments:
    def test_create_department(self):
        response = client.post(
            "/departments/", json={"department_name": "Computer Science"}
        )
        assert response.status_code == 200
        data = response.json()
        assert data["department_name"] == "Computer Science"
        assert "department_id" in data

    def test_get_all_departments(self):
        client.post("/departments/", json={"department_name": "Computer Science"})
        client.post("/departments/", json={"department_name": "Mechanical"})

        response = client.get("/departments/")
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 2

    def test_get_department_by_id(self):
        create_response = client.post(
            "/departments/", json={"department_name": "Computer Science"}
        )
        dept_id = create_response.json()["department_id"]

        response = client.get(f"/departments/{dept_id}")
        assert response.status_code == 200
        data = response.json()
        assert data["department_name"] == "Computer Science"
        assert data["department_id"] == dept_id

    def test_update_department(self):
        create_response = client.post(
            "/departments/", json={"department_name": "Computer Science"}
        )
        dept_id = create_response.json()["department_id"]

        update_response = client.put(
            f"/departments/{dept_id}",
            json={"department_name": "Information Technology"},
        )
        assert update_response.status_code == 200
        data = update_response.json()
        assert data["department_name"] == "Information Technology"

    def test_delete_department(self):
        create_response = client.post(
            "/departments/", json={"department_name": "Computer Science"}
        )
        dept_id = create_response.json()["department_id"]

        delete_response = client.delete(f"/departments/{dept_id}")
        assert delete_response.status_code == 200

        get_response = client.get(f"/departments/{dept_id}")
        assert get_response.status_code == 404

    def test_get_department_not_found(self):
        response = client.get("/departments/999")
        assert response.status_code == 404

    def test_update_department_not_found(self):
        response = client.put(
            "/departments/999", json={"department_name": "Invalid"}
        )
        assert response.status_code == 404

    def test_delete_department_not_found(self):
        response = client.delete("/departments/999")
        assert response.status_code == 404


class TestStudents:
    def test_create_student(self):
        dept_response = client.post(
            "/departments/", json={"department_name": "Computer Science"}
        )
        dept_id = dept_response.json()["department_id"]

        response = client.post(
            "/students/",
            json={"student_name": "John Doe", "department_id": dept_id},
        )
        assert response.status_code == 200
        data = response.json()
        assert data["student_name"] == "John Doe"
        assert data["department_id"] == dept_id
        assert "student_id" in data

    def test_create_student_invalid_department(self):
        response = client.post(
            "/students/",
            json={"student_name": "John Doe", "department_id": 999},
        )
        assert response.status_code == 404

    def test_get_all_students(self):
        dept_response = client.post(
            "/departments/", json={"department_name": "Computer Science"}
        )
        dept_id = dept_response.json()["department_id"]

        client.post(
            "/students/",
            json={"student_name": "John Doe", "department_id": dept_id},
        )
        client.post(
            "/students/",
            json={"student_name": "Jane Smith", "department_id": dept_id},
        )

        response = client.get("/students/")
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 2

    def test_get_student_by_id(self):
        dept_response = client.post(
            "/departments/", json={"department_name": "Computer Science"}
        )
        dept_id = dept_response.json()["department_id"]

        student_response = client.post(
            "/students/",
            json={"student_name": "John Doe", "department_id": dept_id},
        )
        student_id = student_response.json()["student_id"]

        response = client.get(f"/students/{student_id}")
        assert response.status_code == 200
        data = response.json()
        assert data["student_name"] == "John Doe"
        assert data["student_id"] == student_id

    def test_update_student(self):
        dept_response = client.post(
            "/departments/", json={"department_name": "Computer Science"}
        )
        dept_id = dept_response.json()["department_id"]

        student_response = client.post(
            "/students/",
            json={"student_name": "John Doe", "department_id": dept_id},
        )
        student_id = student_response.json()["student_id"]

        update_response = client.put(
            f"/students/{student_id}",
            json={"student_name": "John Smith", "department_id": dept_id},
        )
        assert update_response.status_code == 200
        data = update_response.json()
        assert data["student_name"] == "John Smith"

    def test_delete_student(self):
        dept_response = client.post(
            "/departments/", json={"department_name": "Computer Science"}
        )
        dept_id = dept_response.json()["department_id"]

        student_response = client.post(
            "/students/",
            json={"student_name": "John Doe", "department_id": dept_id},
        )
        student_id = student_response.json()["student_id"]

        delete_response = client.delete(f"/students/{student_id}")
        assert delete_response.status_code == 200

        get_response = client.get(f"/students/{student_id}")
        assert get_response.status_code == 404

    def test_get_student_not_found(self):
        response = client.get("/students/999")
        assert response.status_code == 404

    def test_update_student_not_found(self):
        response = client.put(
            "/students/999", json={"student_name": "Invalid", "department_id": 1}
        )
        assert response.status_code == 404

    def test_delete_student_not_found(self):
        response = client.delete("/students/999")
        assert response.status_code == 404

    def test_get_students_by_department(self):
        dept_response = client.post(
            "/departments/", json={"department_name": "Computer Science"}
        )
        dept_id = dept_response.json()["department_id"]

        client.post(
            "/students/",
            json={"student_name": "John Doe", "department_id": dept_id},
        )
        client.post(
            "/students/",
            json={"student_name": "Jane Smith", "department_id": dept_id},
        )

        response = client.get(f"/students/department/{dept_id}")
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 2
        assert all(s["department_id"] == dept_id for s in data)

    def test_get_students_by_invalid_department(self):
        response = client.get("/students/department/999")
        assert response.status_code == 404


class TestDocumentRAG:
    @pytest.fixture(autouse=True)
    def isolated_vector_store(self, monkeypatch):
        import chromadb
        import rag_service

        collection = chromadb.EphemeralClient().get_or_create_collection(
            name="test_uploaded_documents", metadata={"hnsw:space": "cosine"}
        )
        monkeypatch.setattr(rag_service, "_collection", collection)

        def fake_embed(_client, texts, task_type):
            # Keyword-based vectors so retrieval is deterministic without calling Gemini.
            return [[1.0, 0.0] if "alpha" in t.lower() else [0.0, 1.0] for t in texts]

        monkeypatch.setattr(rag_service, "embed_texts", fake_embed)
        return collection

    def test_upload_text_file_is_stored_and_retrievable(self, isolated_vector_store):
        import rag_service

        content = b"Alpha policy: library opens at 8am. Beta policy: cafeteria closes at 5pm."
        response = client.post(
            "/chatbot/upload",
            files={"file": ("policies.txt", content, "text/plain")},
        )
        assert response.status_code == 200
        body = response.json()
        assert body["filename"] == "policies.txt"
        assert body["chunks"] == 1
        assert isolated_vector_store.count() == 1

        matches = rag_service.retrieve(None, "alpha question")
        assert matches[0]["filename"] == "policies.txt"
        assert "library opens" in matches[0]["text"]

    def test_upload_rejects_unsupported_file_type(self):
        response = client.post(
            "/chatbot/upload",
            files={"file": ("tool.exe", b"MZ", "application/octet-stream")},
        )
        assert response.status_code == 400

    def test_upload_rejects_file_without_readable_text(self):
        response = client.post(
            "/chatbot/upload",
            files={"file": ("blank.txt", b"   \n  ", "text/plain")},
        )
        assert response.status_code == 400

    def test_chunking_overlaps_long_text(self):
        import rag_service

        text = "word " * 1000
        chunks = rag_service.chunk_text(text)
        assert len(chunks) > 1
        assert all(len(c) <= rag_service.CHUNK_SIZE for c in chunks)
        assert chunks[1][:rag_service.CHUNK_OVERLAP] == chunks[0][-rag_service.CHUNK_OVERLAP:]

    def test_chat_prompt_includes_retrieved_context(self, monkeypatch):
        import routers.chatbot as chatbot

        monkeypatch.setattr(
            chatbot.rag_service,
            "retrieve",
            lambda _client, _query: [{"text": "Alpha fact", "filename": "facts.txt", "distance": 0.1}],
        )
        prompt = chatbot.build_message_with_context("What is alpha?")
        assert "[From facts.txt]" in prompt
        assert prompt.endswith("User question: What is alpha?")


class TestChatbotClassTools:
    @pytest.fixture
    def seeded(self, monkeypatch):
        import routers.chatbot as chatbot

        monkeypatch.setattr(chatbot, "SessionLocal", TestingSessionLocal)
        db = TestingSessionLocal()
        dept = models.Department(department_name="Computer Science")
        db.add(dept)
        db.flush()
        teacher = models.Teacher(teacher_name="Dr. Rao", department_id=dept.department_id)
        db.add(teacher)
        db.flush()
        math_class = models.ClassRoom(
            class_name="BSc Year 1 A", department_id=dept.department_id, teacher_id=teacher.teacher_id
        )
        empty_class = models.ClassRoom(class_name="MSc Year 2", department_id=dept.department_id)
        db.add_all([math_class, empty_class])
        db.flush()
        alice = models.Student(student_name="Alice", department_id=dept.department_id)
        bob = models.Student(student_name="Bob", department_id=dept.department_id)
        db.add_all([alice, bob])
        db.flush()
        db.add_all([
            models.Enrollment(class_id=math_class.class_id, student_id=alice.student_id),
            models.Enrollment(class_id=math_class.class_id, student_id=bob.student_id),
        ])
        db.commit()
        db.close()
        return chatbot

    def test_list_classes_includes_teacher_and_student_count(self, seeded):
        result = seeded.list_classes()
        by_name = {c["class_name"]: c for c in result["classes"]}
        assert result["count"] == 2
        assert by_name["BSc Year 1 A"]["teacher_name"] == "Dr. Rao"
        assert by_name["BSc Year 1 A"]["student_count"] == 2
        assert by_name["MSc Year 2"]["teacher_name"] is None
        assert by_name["MSc Year 2"]["student_count"] == 0

    def test_search_classes_by_name_is_case_insensitive(self, seeded):
        result = seeded.search_classes_by_name("year 1")
        assert [c["class_name"] for c in result["classes"]] == ["BSc Year 1 A"]
        assert seeded.search_classes_by_name("physics")["count"] == 0

    def test_list_students_in_class_returns_enrolled_students_only(self, seeded):
        result = seeded.list_students_in_class("bsc year 1")
        assert result["count"] == 2
        assert [s["student_name"] for s in result["students"]] == ["Alice", "Bob"]
        assert seeded.list_students_in_class("MSc")["count"] == 0


class TestChatbotWriteTools:
    @pytest.fixture
    def chatbot(self, monkeypatch):
        import routers.chatbot as chatbot

        monkeypatch.setattr(chatbot, "SessionLocal", TestingSessionLocal)
        db = TestingSessionLocal()
        cs = models.Department(department_name="Computer Science")
        physics = models.Department(department_name="Physics")
        db.add_all([cs, physics])
        db.flush()
        db.add(models.Student(student_name="Alice", department_id=cs.department_id))
        db.commit()
        db.close()
        return chatbot

    def test_add_department_rejects_duplicates_case_insensitively(self, chatbot):
        assert "message" in chatbot.add_department("Chemistry")
        assert "error" in chatbot.add_department("  chemistry ")
        assert chatbot.list_departments()["count"] == 3

    def test_add_student_resolves_department_name(self, chatbot):
        result = chatbot.add_student("Carol", "physics")
        assert result["student"]["department_name"] == "Physics"
        assert "error" in chatbot.add_student("Dan", "Biology")

    def test_delete_department_refuses_when_students_exist(self, chatbot):
        cs_id = chatbot._find_department_by_name(TestingSessionLocal(), "Computer Science").department_id
        assert "error" in chatbot.delete_department(cs_id)
        assert chatbot.list_departments()["count"] == 2

    def test_delete_empty_department_and_student(self, chatbot):
        db = TestingSessionLocal()
        physics_id = chatbot._find_department_by_name(db, "Physics").department_id
        alice_id = db.query(models.Student).filter_by(student_name="Alice").one().student_id
        db.close()
        assert "message" in chatbot.delete_department(physics_id)
        assert "message" in chatbot.delete_student(alice_id)
        assert "error" in chatbot.delete_student(alice_id)
        assert chatbot.list_departments()["count"] == 1

    def test_update_department_rejects_existing_name(self, chatbot):
        db = TestingSessionLocal()
        physics_id = chatbot._find_department_by_name(db, "Physics").department_id
        db.close()
        assert "error" in chatbot.update_department(physics_id, "computer science")
        assert "message" in chatbot.update_department(physics_id, "Applied Physics")
        assert chatbot.list_departments()["departments"][-1]["department_name"] == "Applied Physics"

    def test_update_student_renames_and_moves_department(self, chatbot):
        db = TestingSessionLocal()
        alice_id = db.query(models.Student).filter_by(student_name="Alice").one().student_id
        db.close()
        result = chatbot.update_student(alice_id, student_name="Alicia", department_name="physics")
        assert result["student"]["student_name"] == "Alicia"
        assert result["student"]["department_name"] == "Physics"
        assert "error" in chatbot.update_student(alice_id)
        assert chatbot.list_all_students()["students"][0]["student_name"] == "Alicia"

