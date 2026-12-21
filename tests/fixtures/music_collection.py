"""A private, silent collection with locally provided jacket photos. No network."""
import os
import shutil
import sys
import wave
from pathlib import Path

from mutagen.id3 import TALB, TIT2, TPE1
from mutagen.wave import WAVE

ui,photos=map(Path,sys.argv[1:])
home=Path.home()
assert os.getenv("QUICKINTOSH_ISOLATED")=="1" and ui.parent==home and home.name.startswith("qi-review-gaming-")
sys.path.insert(0,str(ui/"tahoedock"))
import music_library as music

songs=[
    ("midnight","Midnight City","M83","Hurry Up, We're Dreaming",243),
    ("currents","The Less I Know The Better","Tame Impala","Currents",216),
    ("discovery","One More Time","Daft Punk","Discovery",320),
    ("depression","Space Song","Beach House","Depression Cherry",320),
    ("fantasy","Oceans Niagara","M83","Fantasy",271),
    ("youth","We Own the Sky","M83","Saturdays = Youth",300),
    ("dawn","Don't Save Us from the Flames","M83","Before the Dawn Heals Us",257),
    ("aurora","Faróis","Lia Moura","",222)
]
db=music.database()
for rank,(key,title,artist,album,duration) in enumerate(songs):
    path=home/"Music"/key
    path.mkdir(parents=True)
    cover=ui/"assets/wallpapers/jonatan.jpg" if key=="aurora" else photos/(key+".jpg")
    shutil.copyfile(cover,path/"cover.jpg")
    file=path/(title+".wav")
    with wave.open(str(file),"wb") as audio:
        audio.setparams((1,1,8000,0,"NONE","not compressed"))
        audio.writeframes(b"\x80"*(duration*8000))
    track=WAVE(file)
    track.add_tags()
    for frame,value in ((TIT2,title),(TPE1,artist),(TALB,album)):
        track.tags.add(frame(encoding=3,text=[value]))
    track.save()
    if key=="aurora":
        lyric=["A noite acende a cidade","E eu sigo sem saber","Se essa estrada ainda lembra",
               "O caminho até você","Entre os faróis, o céu se abre","O mar respira devagar",
               "E na janela do teu carro","O sol ensaia voltar"]
        file.with_suffix(".lrc").write_text("\n".join(f"[01:{10*i:02d}.00]{line}" if i<6
              else f"[02:{10*i-60:02d}.00]{line}" for i,line in enumerate(lyric)))
    with db:
        music.write(db,[music.read_song(file)])
        db.execute("UPDATE songs SET played=? WHERE id=?",(100-rank,music.uid(file)))
for name,start in (("Noite na estrada",0),("Última viagem",1),("Calma",2),("Para explorar",3),("Clássicos",4),("Foco",6)):
    playlist=music.request(db,{"op":"make","name":name})["list"]
    for key,title,*_ in songs[start:]:
        music.request(db,{"op":"add","list":playlist,"id":music.uid(home/"Music"/key/(title+".wav"))})
db.close()
