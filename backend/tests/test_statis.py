from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.main import sajikan_frontend


def test_spa_dan_tidak_keluar_folder(tmp_path):
    folder = tmp_path / "static"
    folder.mkdir()
    (folder / "index.html").write_text("HALAMAN")
    (folder / "a.js").write_text("JS")
    (tmp_path / "rahasia.txt").write_text("RAHASIA")
    app = FastAPI()
    sajikan_frontend(app, folder)
    c = TestClient(app)
    assert c.get("/a.js").text == "JS"
    assert c.get("/unit").text == "HALAMAN"
    assert c.get("/..%2Frahasia.txt").text == "HALAMAN"
    assert c.get("/api/tidak-ada").status_code == 404
