"""dd keeps a temporary folder of a fixed name in the current directory while it reads or writes
a BDD in JSON. One left by a killed process, or in use by another, must not matter."""
from flamapy.metamodels.bdd_metamodel.models import BDDModel
from flamapy.metamodels.bdd_metamodel.operations import BDDConfigurationsNumber
from flamapy.metamodels.bdd_metamodel.transformations import FmToBDD
from flamapy.metamodels.fm_metamodel.transformations import UVLReader


def test_save_and_load_with_a_folder_left_by_another_process(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / '__shelve__').mkdir()
    model = tmp_path / 'model.uvl'
    model.write_text('features\n    R\n        optional\n            A\n            B\n')
    bdd = FmToBDD(UVLReader(str(model)).transform()).transform()
    bdd.save_bdd('bdd.json', [bdd.root], 'json')
    loaded = BDDModel.load_bdd('bdd.json')
    assert BDDConfigurationsNumber().execute(loaded).get_result() == 4
    assert sorted(path.name for path in tmp_path.iterdir()) == [
        '__shelve__', 'bdd.json', 'model.uvl']
