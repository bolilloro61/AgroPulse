import unittest

from fastapi.testclient import TestClient

from fastapi import HTTPException

from main import (
    app,
    get_current_user_id,
    get_current_user_role,
    get_firestore,
    _require_measurement_edit_permission,
)
from recommendations import CropThresholds, evaluate_measurement


THRESHOLDS = CropThresholds.model_validate(
    {
        "temperature": {"min": 18, "max": 27, "minLetal": 2, "maxCrit": 32},
        "humidity": {"min": 60, "max": 80, "minCrit": 45, "maxCrit": 85},
    }
)


class FakeDocument:
    def __init__(self, document_id: str, data: dict[str, object]) -> None:
        self.id = document_id
        self._data = data
        self.exists = True

    def get(self) -> "FakeDocument":
        return self

    def to_dict(self) -> dict[str, object]:
        return self._data


class FakeCollection:
    def __init__(self, documents: dict[str, dict[str, object]]) -> None:
        self.documents = documents

    def stream(self) -> list[FakeDocument]:
        return [
            FakeDocument(document_id, data)
            for document_id, data in self.documents.items()
        ]

    def document(self, document_id: str) -> FakeDocument:
        return FakeDocument(document_id, self.documents[document_id])


class FakeFirestore:
    def collection(self, collection_name: str) -> FakeCollection:
        if collection_name != "crops":
            raise AssertionError(f"Unexpected collection: {collection_name}")
        return FakeCollection(
            {
                "tomate-saladette": {
                    "name": "Tomate Saladette",
                    "icon": "🍅",
                    "thresholds": THRESHOLDS.model_dump(by_alias=True),
                }
            }
        )


class AccessSnapshot:
    def __init__(self, document_id: str, data: dict[str, object] | None) -> None:
        self.id = document_id
        self._data = data
        self.exists = data is not None

    def get(self) -> "AccessSnapshot":
        return self

    def to_dict(self) -> dict[str, object] | None:
        return self._data


class AccessCollection:
    def __init__(self, documents: dict[str, dict[str, object]]) -> None:
        self.documents = documents

    def document(self, document_id: str) -> AccessSnapshot:
        return AccessSnapshot(document_id, self.documents.get(document_id))

    def stream(self) -> list[AccessSnapshot]:
        return [
            AccessSnapshot(document_id, data)
            for document_id, data in self.documents.items()
        ]


class AccessFirestore:
    def __init__(self, assigned_plot_ids: list[str]) -> None:
        self.collections = {
            "users": {
                "worker-1": {
                    "role": "Trabajador",
                    "farmIds": ["farm-1"],
                    "plotAssignments": {"farm-1": assigned_plot_ids},
                }
            },
            "farms": {
                "farm-1": {
                    "userId": "manager-1",
                    "workerCode": "314159",
                    "name": "Finca de prueba",
                    "location": "Sector norte",
                    "plots": [
                        {
                            "id": "plot-1",
                            "name": "Lote 1",
                            "cropId": "tomate-saladette",
                            "cropType": "Tomate Saladette",
                        }
                    ],
                }
            },
            "crops": {
                "tomate-saladette": {
                    "name": "Tomate Saladette",
                    "icon": "🍅",
                    "thresholds": THRESHOLDS.model_dump(by_alias=True),
                }
            },
        }

    def collection(self, collection_name: str) -> AccessCollection:
        return AccessCollection(self.collections.get(collection_name, {}))


class RecommendationTests(unittest.TestCase):
    def test_api_evaluates_using_crop_thresholds_from_firestore(self) -> None:
        app.dependency_overrides[get_firestore] = lambda: FakeFirestore()
        try:
            with TestClient(app) as client:
                response = client.post(
                    "/api/recommendations/evaluate",
                    json={
                        "cropId": "tomate-saladette",
                        "humidity": 70,
                        "temperature": 23,
                        "situation": "Condición estable",
                    },
                )
        finally:
            app.dependency_overrides.clear()

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["tipo"], "optimo")

    def test_lethal_temperature_takes_priority(self) -> None:
        result = evaluate_measurement("Tomate Saladette", 70, 2, "Condición estable", THRESHOLDS)

        self.assertEqual(result.tipo, "helada")
        self.assertEqual(result.nivel, "Emergencia por Helada")

    def test_sudden_humidity_drop_is_critical_even_inside_optimal_range(self) -> None:
        result = evaluate_measurement(
            "Tomate Saladette", 70, 23, "Caída brusca de humedad (-15%)", THRESHOLDS
        )

        self.assertEqual(result.tipo, "critico")

    def test_high_humidity_recommends_drainage_and_pausing_irrigation(self) -> None:
        result = evaluate_measurement("Tomate Saladette", 81, 23, "Condición estable", THRESHOLDS)

        self.assertEqual(result.nivel, "Precaución por Sobresaturación")
        self.assertIn("drenaje", result.accion)

    def test_values_inside_crop_thresholds_are_optimal(self) -> None:
        result = evaluate_measurement("Tomate Saladette", 70, 23, "Condición estable", THRESHOLDS)

        self.assertEqual(result.tipo, "optimo")


class AccessControlTests(unittest.TestCase):
    def _get_plot(self, assigned_plot_ids: list[str]):
        app.dependency_overrides[get_current_user_id] = lambda: "worker-1"
        app.dependency_overrides[get_current_user_role] = lambda: "Trabajador"
        app.dependency_overrides[get_firestore] = lambda: AccessFirestore(assigned_plot_ids)
        try:
            with TestClient(app) as client:
                return client.get("/api/farms/farm-1/plots/plot-1")
        finally:
            app.dependency_overrides.clear()

    def test_worker_can_open_assigned_plot(self) -> None:
        response = self._get_plot(["plot-1"])
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["plot"]["id"], "plot-1")

    def test_worker_cannot_open_unassigned_plot(self) -> None:
        response = self._get_plot([])
        self.assertEqual(response.status_code, 404)

    def test_worker_can_see_farm_and_all_plot_names_without_access_to_all_measurements(self) -> None:
        app.dependency_overrides[get_current_user_id] = lambda: "worker-1"
        app.dependency_overrides[get_current_user_role] = lambda: "Trabajador"
        app.dependency_overrides[get_firestore] = lambda: AccessFirestore([])
        try:
            with TestClient(app) as client:
                response = client.get("/api/farms")
        finally:
            app.dependency_overrides.clear()

        self.assertEqual(response.status_code, 200)
        farm = response.json()[0]
        self.assertEqual(farm["plots"][0]["id"], "plot-1")
        self.assertFalse(farm["plots"][0]["assigned"])
        self.assertNotIn("workerCode", farm)
        self.assertNotIn("userId", farm)

    def test_worker_cannot_create_a_farm(self) -> None:
        app.dependency_overrides[get_current_user_id] = lambda: "worker-1"
        app.dependency_overrides[get_current_user_role] = lambda: "Trabajador"
        app.dependency_overrides[get_firestore] = lambda: AccessFirestore([])
        try:
            with TestClient(app) as client:
                response = client.post(
                    "/api/farms",
                    json={"name": "Finca ajena", "location": "Sector norte"},
                )
        finally:
            app.dependency_overrides.clear()

        self.assertEqual(response.status_code, 403)

    def test_worker_cannot_delete_measurements(self) -> None:
        app.dependency_overrides[get_current_user_id] = lambda: "worker-1"
        app.dependency_overrides[get_current_user_role] = lambda: "Trabajador"
        app.dependency_overrides[get_firestore] = lambda: AccessFirestore([])
        try:
            with TestClient(app) as client:
                response = client.delete("/api/measurements/measurement-1")
        finally:
            app.dependency_overrides.clear()

        self.assertEqual(response.status_code, 403)

    def test_manager_cannot_assign_a_plot_from_another_farm(self) -> None:
        app.dependency_overrides[get_current_user_id] = lambda: "manager-1"
        app.dependency_overrides[get_current_user_role] = lambda: "Gerente"
        app.dependency_overrides[get_firestore] = lambda: AccessFirestore([])
        try:
            with TestClient(app) as client:
                response = client.put(
                    "/api/farms/farm-1/workers/worker-1/assignments",
                    json={"plotIds": ["foreign-plot"]},
                )
        finally:
            app.dependency_overrides.clear()

        self.assertEqual(response.status_code, 422)

    def test_worker_cannot_edit_another_workers_measurement(self) -> None:
        with self.assertRaises(HTTPException) as raised:
            _require_measurement_edit_permission(
                "Trabajador", "worker-1", {"createdById": "worker-2"}
            )
        self.assertEqual(raised.exception.status_code, 404)

    def test_manager_can_edit_measurement_created_by_worker(self) -> None:
        _require_measurement_edit_permission(
            "Gerente", "manager-1", {"createdById": "worker-1"}
        )


class _MemDocRef:
    def __init__(self, store: dict[str, dict[str, object]], doc_id: str) -> None:
        self._store = store
        self.id = doc_id

    def get(self) -> FakeDocument:
        if self.id in self._store:
            return FakeDocument(self.id, dict(self._store[self.id]))
        doc = FakeDocument(self.id, {})
        doc.exists = False
        return doc

    def set(self, data: dict[str, object]) -> None:
        self._store[self.id] = dict(data)

    def update(self, data: dict[str, object]) -> None:
        target = self._store[self.id]
        for key, value in data.items():
            if "." in key:
                parent, child = key.split(".", 1)
                nested = dict(target.get(parent) or {})  # type: ignore[arg-type]
                nested[child] = value
                target[parent] = nested
            else:
                target[key] = value


class _MemCollection:
    def __init__(self, store: dict[str, dict[str, object]], name: str) -> None:
        self._store = store
        self._name = name
        self._filters: list[tuple[str, str, object]] = []

    def document(self, doc_id: str | None = None) -> _MemDocRef:
        if doc_id is None:
            doc_id = f"{self._name}-{len(self._store) + 1}"
        return _MemDocRef(self._store, doc_id)

    def where(self, filter=None, **_kwargs: object) -> "_MemCollection":
        clone = _MemCollection(self._store, self._name)
        clone._filters = list(self._filters)
        if filter is not None:
            clone._filters.append((filter.field_path, filter.op_string, filter.value))
        return clone

    def stream(self) -> list[FakeDocument]:
        results: list[FakeDocument] = []
        for doc_id, data in self._store.items():
            matched = True
            for field, op, val in self._filters:
                cur = data.get(field)
                if op == "==" and cur != val:
                    matched = False
                elif op == "array_contains" and (not isinstance(cur, list) or val not in cur):
                    matched = False
            if matched:
                results.append(FakeDocument(doc_id, dict(data)))
        return results


class _MemFirestore:
    def __init__(self) -> None:
        self.collections: dict[str, dict[str, dict[str, object]]] = {
            "crops": {
                "tomate-saladette": {
                    "name": "Tomate Saladette",
                    "icon": "🍅",
                    "thresholds": {
                        "temperature": {"min": 18, "max": 27, "minLetal": 2, "maxCrit": 32},
                        "humidity": {"min": 60, "max": 80},
                    },
                }
            },
            "farms": {
                "farm-1": {
                    "name": "Finca Norte",
                    "location": "Valle",
                    "userId": "manager-1",
                    "plots": [
                        {
                            "id": "plot-1",
                            "name": "Parcela A",
                            "cropId": "tomate-saladette",
                            "cropType": "Tomate Saladette",
                            "cropIcon": "🍅",
                            "thresholds": {
                                "temperature": {"min": 18, "max": 27, "minLetal": 2, "maxCrit": 32},
                                "humidity": {"min": 60, "max": 80},
                            },
                        }
                    ],
                }
            },
            "users": {
                "manager-1": {"role": "Gerente", "displayName": "Ana Gerente"},
                "worker-1": {
                    "role": "Trabajador",
                    "displayName": "Luis Campo",
                    "email": "luis@agropulse.test",
                    "farmIds": ["farm-1"],
                    "plotAssignments": {"farm-1": ["plot-1"]},
                },
            },
            "measurements": {},
            "alerts": {},
            "tasks": {},
        }

    def collection(self, name: str) -> _MemCollection:
        return _MemCollection(self.collections.setdefault(name, {}), name)


class DashboardAlertTaskTests(unittest.TestCase):
    def test_task_requires_explicit_completion_and_only_assigned_alerts_are_visible(self) -> None:
        db = _MemFirestore()

        # 1. Worker logs critical low humidity -> creates active alert
        app.dependency_overrides[get_current_user_id] = lambda: "worker-1"
        app.dependency_overrides[get_current_user_role] = lambda: "Trabajador"
        app.dependency_overrides[get_firestore] = lambda: db
        try:
            with TestClient(app) as client:
                res = client.post(
                    "/api/farms/farm-1/plots/plot-1/measurements",
                    json={
                        "date": "2026-11-28T10:00:00",
                        "humidity": 35,
                        "temperature": 22,
                        "situation": "Suelo seco",
                        "notes": "",
                    },
                )
                self.assertEqual(res.status_code, 201)

                # 2. Manager sees active alert and assigns it to worker-1
                app.dependency_overrides[get_current_user_id] = lambda: "manager-1"
                app.dependency_overrides[get_current_user_role] = lambda: "Gerente"
                mgr_res = client.get("/api/dashboard/manager")
                self.assertEqual(mgr_res.status_code, 200)
                active_alerts = mgr_res.json()["activeAlerts"]
                self.assertEqual(len(active_alerts), 1)
                alert_id = active_alerts[0]["id"]

                assign_res = client.post(
                    f"/api/alerts/{alert_id}/assign",
                    json={"workerId": "worker-1"},
                )
                self.assertEqual(assign_res.status_code, 200)
                self.assertEqual(assign_res.json()["task"]["status"], "pending")
                task_id = assign_res.json()["task"]["id"]

                forbidden_worker_dashboard = client.get("/api/dashboard/worker")
                self.assertEqual(forbidden_worker_dashboard.status_code, 403)

                db.collection("alerts").document("unassigned-alert").set(
                    {
                        "farmId": "farm-1",
                        "plotId": "plot-1",
                        "status": "active",
                        "assignedWorkerId": None,
                    }
                )
                app.dependency_overrides[get_current_user_id] = lambda: "worker-1"
                app.dependency_overrides[get_current_user_role] = lambda: "Trabajador"
                worker_dash = client.get("/api/dashboard/worker")
                self.assertEqual(worker_dash.status_code, 200)
                self.assertEqual(
                    [alert["id"] for alert in worker_dash.json()["activeAlerts"]],
                    [alert_id],
                )

                db.collection("tasks").document("foreign-task").set(
                    {
                        "workerId": "worker-2",
                        "farmId": "farm-2",
                        "plotId": "plot-1",
                        "status": "pending",
                    }
                )
                forbidden_task_res = client.post(
                    "/api/farms/farm-1/plots/plot-1/measurements",
                    json={
                        "date": "2026-11-28T11:00:00",
                        "humidity": 70,
                        "temperature": 22,
                        "situation": "Condición estable",
                        "notes": "",
                        "completeTaskIds": ["foreign-task"],
                    },
                )
                self.assertEqual(forbidden_task_res.status_code, 404)

                # Stable measurements resolve alerts, but tasks need explicit confirmation.
                app.dependency_overrides[get_current_user_id] = lambda: "worker-1"
                app.dependency_overrides[get_current_user_role] = lambda: "Trabajador"
                stable_res = client.post(
                    "/api/farms/farm-1/plots/plot-1/measurements",
                    json={
                        "date": "2026-11-28T12:00:00",
                        "humidity": 70,
                        "temperature": 22,
                        "situation": "Condición estable",
                        "notes": "Riego completado",
                    },
                )
                self.assertEqual(stable_res.status_code, 201)

                worker_dash = client.get("/api/dashboard/worker")
                self.assertEqual(worker_dash.status_code, 200)
                payload = worker_dash.json()
                self.assertEqual(len(payload["activeAlerts"]), 0)
                self.assertEqual(len(payload["tasks"]), 1)
                self.assertEqual(payload["tasks"][0]["status"], "pending")

                completed_res = client.post(
                    "/api/farms/farm-1/plots/plot-1/measurements",
                    json={
                        "date": "2026-11-28T13:00:00",
                        "humidity": 70,
                        "temperature": 22,
                        "situation": "Condición estable",
                        "notes": "Tarea confirmada",
                        "completeTaskIds": [task_id],
                    },
                )
                self.assertEqual(completed_res.status_code, 201)

                app.dependency_overrides[get_current_user_id] = lambda: "manager-1"
                app.dependency_overrides[get_current_user_role] = lambda: "Gerente"
                mgr_after = client.get("/api/dashboard/manager")
                self.assertEqual(mgr_after.status_code, 200)
                self.assertEqual(len(mgr_after.json()["tasks"]), 1)
                self.assertEqual(mgr_after.json()["tasks"][0]["status"], "resolved")
        finally:
            app.dependency_overrides.clear()


if __name__ == "__main__":
    unittest.main()
