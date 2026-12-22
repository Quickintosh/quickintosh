import ast,base64,json,os,unittest
from pathlib import Path
from types import SimpleNamespace
SOURCE=Path(__file__).resolve().parents[1]/'modules/quickintosh/desktop-profile.py'
def functions(*names):
 tree=ast.parse(SOURCE.read_text())
 return ast.Module(body=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in names],type_ignores=[])
class ProfileDefaults(unittest.TestCase):
 """Ubuntu: Quickintosh's first session captured Yaru's absence (GNOME, with ubuntu-settings, had been replaced) as
 gtk-theme 'Adwaita'. Leaving wrote 'Adwaita' as the person's own value, and GNOME came back without Yaru."""
 def scope(self,user_keys):
  calls=[]
  def run(*args):
   calls.append(list(args))
   return SimpleNamespace(returncode=0,stdout="'Adwaita'" if args[:2]==('gsettings','get') else '{}',stderr='')
  scope={'run':run,'json':json,'base64':base64,'os':os,'FILES':[],'CONFIG':Path('/nonexistent'),
         'KEYS':[('org.gnome.desktop.interface','gtk-theme'),('org.gnome.desktop.interface','icon-theme')],
         'user_set':lambda schema,key:key in user_keys}
  exec(compile(functions('capture','restore'),'profile','exec'),scope)
  return scope,calls
 def test_keys_the_person_never_set_go_back_to_the_default(self):
  scope,calls=self.scope({'icon-theme'})
  scope['restore'](scope['capture']())
  self.assertIn(['gsettings','reset','org.gnome.desktop.interface','gtk-theme'],calls)
  self.assertIn(['gsettings','set','org.gnome.desktop.interface','icon-theme',"'Adwaita'"],calls)
  self.assertNotIn(['gsettings','set','org.gnome.desktop.interface','gtk-theme',"'Adwaita'"],calls)
 def test_a_snapshot_from_before_this_still_sets_its_values(self):
  scope,calls=self.scope(set())
  scope['restore']({'files':{},'settings':[['org.gnome.desktop.interface','gtk-theme',"'Yaru'"]]})
  self.assertIn(['gsettings','set','org.gnome.desktop.interface','gtk-theme',"'Yaru'"],calls)
if __name__=='__main__':unittest.main()
