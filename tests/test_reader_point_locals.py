"""Keep point identities separate from profile/source dispatch names."""
import ast,unittest
from pathlib import Path
class PointLocals(unittest.TestCase):
    def test_composed_reader_points_do_not_use_profile_dispatch_names(self):
        root=Path(__file__).resolve().parents[1]
        for name in ('rnav_point_sections','guarded_rnav_sections'):
            tree=ast.parse((root/'tools/aip/readers'/(name+'.py')).read_text(encoding='utf-8'))
            forbidden=[n for n in ast.walk(tree) if isinstance(n,ast.Subscript) and isinstance(n.value,ast.Name) and n.value.id in ('p','profile') and isinstance(n.slice,ast.Constant) and n.slice.value in ('id','zone','reader')]
            self.assertEqual(forbidden,[],name)
if __name__=='__main__':unittest.main()
