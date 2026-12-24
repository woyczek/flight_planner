"""Read both AeroDB per-dataset folders and legacy country snapshots.
An empty modern dataset can fall back to the newest older nonempty snapshot.
Legacy supplements are merged only when they declare the same AIRAC date.

Lecture en avance (Optimisation, 24 déc. 2026) : le premier calcul de route lit quelque 700 petits fichiers de sia/base. Lus un par un, ils coûtent
3 à 5 s quand le système ne les a plus en cache (le matin, après un redémarrage : chaque ouverture attend son contrôle), contre 0,3 s quand huit fils
les ouvrent ensemble. `zones()` rend donc les Zone des dossiers dans l'ordre, pendant qu'un groupe de PREFETCH_WORKERS fils lit leurs fichiers à
l'avance (des octets seulement, une fenêtre d'au plus PREFETCH_MAX tenus à la fois) ; le choix des jeux ne change pas : `dataset` décide sur le même contenu, dans le
même ordre, et un fichier que le groupe n'a pas pu lire est relu ici comme avant (même erreur). Les noms d'un dossier de cycle sont lus une fois
(os.scandir) au lieu d'un `exists` par jeu.
"""
import json,os,re
from concurrent.futures import ThreadPoolExecutor

KINDS=('aeroindex','points','navaids','vrp','airways')      # les jeux que engine.Nav demande à chaque zone (les seuls lus en avance)
PREFETCH_WORKERS=8
PREFETCH_MAX=32*1024*1024      # octets tenus À LA FOIS par la fenêtre de lecture en avance (elle avance zone après zone) ; un petit poste n'en tient pas plus

def load(path,raw=None):
    """Le contenu JSON d'un fichier de jeu : `raw` ses octets déjà lus (par le groupe de zones()), sinon lus ici."""
    return json.loads(path.read_text(encoding='utf-8-sig') if raw is None else raw.decode('utf-8-sig'))

def _bytes(path,size):
    """Les octets du fichier, `size` au plus (la taille vue au listage, celle que le budget a comptée) ; None s'il a grandi depuis : il est alors lu à son tour, comme avant."""
    with open(path,'rb') as f:data=f.read(size+1)
    return data if len(data)<=size else None

class Zone:
    def __init__(self,folder,date):
        self.folder=folder;self.date=str(date);self.cache={}
        self.folders=sorted((p for p in folder.iterdir() if p.is_dir() and re.fullmatch(r'\d{4}-\d\d-\d\d',p.name) and p.name<=self.date),reverse=True)
        self.flat=sorted((p for p in folder.glob('*.json') if re.fullmatch(r'\d{4}-\d\d-\d\d',p.stem) and p.stem<=self.date),reverse=True)
        self.cycles={};self.sources={};self.names={};self.raw={}
    def files(self,folder):
        """{nom : taille} des fichiers ordinaires d'un dossier de cycle, lus une fois (os.scandir : la taille vient avec le nom)."""
        if folder not in self.names:
            names={}
            try:
                with os.scandir(folder) as it:
                    for e in it:
                        try:
                            if e.is_file():names[e.name]=e.stat().st_size
                        except OSError:continue
            except OSError:pass
            self.names[folder]=names
        return self.names[folder]
    def size(self,path):
        """La taille d'un candidat (celle du dossier lu, sinon os.stat) ; None s'il ne se lit pas."""
        known=self.names.get(path.parent,{}).get(path.name)
        if known is not None:return known
        try:return path.stat().st_size
        except OSError:return None
    def candidates(self):
        """Les fichiers que `dataset` peut lire pour les jeux de KINDS, du plus récent au plus ancien."""
        return [folder/(kind+'.json') for folder in self.folders for kind in KINDS if kind+'.json' in self.files(folder)]+list(self.flat)
    def read(self,path):
        if path not in self.cache:self.cache[path]=load(path,self.raw.pop(path,None))
        return self.cache[path]
    def dataset(self,kind):
        options=[]
        for folder in self.folders:
            if kind+'.json' in self.files(folder):options.append((folder.name,0,folder/(kind+'.json')))
        options += [(p.stem,1,p) for p in self.flat]
        selected=None;cycle=None;sources=[]
        for stamp,legacy,p in sorted(options,key=lambda item:(item[0],-item[1]),reverse=True):
            if cycle and stamp<cycle:break
            d=self.read(p);declared=str(d.get('cycle',stamp))
            if declared>self.date:continue
            if legacy:
                data=d.get('aero',{}).get('aerodromes' if kind=='aeroindex' else kind,[])
            else:data=d.get('data',[])
            if not data or kind=='aeroindex' and isinstance(data,dict) and not data.get('rows'):continue
            if kind!='aeroindex' and not isinstance(data,list):continue
            if selected is None:selected=data;cycle=declared;sources=[str(p)]
            elif declared==cycle and kind in ['points','navaids','vrp','airways'] and isinstance(data,list):
                selected=[*selected,*data];sources.append(str(p))
        self.cycles[kind]=cycle;self.sources[kind]=sources
        return selected if selected is not None else []


def zones(folders,day,workers=None):
    """La Zone de chaque dossier de `folders`, dans l'ordre, ses fichiers lus À L'AVANCE par un groupe de fils (voir plus haut) ; workers=0 : aucune lecture en avance.
    Une FENÊTRE glissante : les lectures sont demandées dans l'ordre des zones tant que les octets tenus restent sous PREFETCH_MAX ; ceux d'une zone sont rendus à sa
    Zone avant qu'elle ne soit donnée, lâchés dès qu'elle est passée, et la fenêtre avance alors. Un fichier que la fenêtre n'a pas atteint est lu à son tour, comme avant."""
    built=[Zone(f,day) for f in folders]
    workers=PREFETCH_WORKERS if workers is None else workers
    if workers<=0:
        yield from built
        return
    queue=[(i,p,size) for i,z in enumerate(built) for p in z.candidates() for size in [z.size(p)] if size is not None]
    pending=[[] for _ in built]
    state={'at':0,'held':0}
    with ThreadPoolExecutor(workers,thread_name_prefix='nav-prefetch') as pool:
        def fill(done):
            """Demande les lectures suivantes, dans l'ordre, tant que la fenêtre a la place ; celles d'une zone déjà passée sont laissées."""
            while state['at']<len(queue):
                i,p,size=queue[state['at']]
                if i<=done:state['at']+=1;continue
                if state['held']+size>PREFETCH_MAX:
                    if state['held']==0:state['at']+=1;continue      # plus grand que toute la fenêtre : lu à son tour
                    return
                state['held']+=size;state['at']+=1
                pending[i].append((p,size,pool.submit(_bytes,p,size)))
        try:
            fill(-1)
            for i,z in enumerate(built):
                for p,_size,f in pending[i]:
                    try:raw=f.result()
                    except OSError:raw=None      # relu à son tour par Zone.read : la même erreur qu'avant
                    if raw is not None:z.raw[p]=raw
                yield z
                z.raw.clear()
                state['held']-=sum(size for _p,size,_f in pending[i]);pending[i]=[]
                fill(i)
        finally:
            for mine in pending:
                for _p,_s,f in mine:f.cancel()
