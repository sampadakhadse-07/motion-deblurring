"""The application uses the method code of the project itself (../src), not a copy of it."""
import os

import pipeline as P
import src.restoration

PROJECT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def test_pipeline_uses_project_src():
    assert P.restoration is src.restoration
    assert os.path.samefile(os.path.dirname(src.restoration.__file__), os.path.join(PROJECT, "src"))


def test_no_copy_of_the_method_in_the_app():
    app = os.path.join(PROJECT, "web_application")
    assert not os.path.exists(os.path.join(app, "deblur_core"))
