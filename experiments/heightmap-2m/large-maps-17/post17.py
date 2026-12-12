"""Substitutions for PLAY only. No changes to the timed guest."""
from pathlib import Path

FLUSH='                k,pad.isConnected(),a.x,a.z,media.n,p.n,s.m.sent,foot.reason);\n            }\n'
POST='if(!route&&k%20==0){'


def queued():
    block=Path(__file__).with_name('postflip17.inc').read_text('utf-8')
    return [('int main(){\n',block+'int main(){\n')]+[
        ('printf("'+label,'post17::add("'+label) for label in
        ('H15 pad k=', 'H10 mainToFlip=', 'H9 reveal frame=', 'H9 clip=', 'H6 play frame=')
        ]+[(FLUSH,FLUSH+'            post17::send(media.pending);\n')]


def bracket():
    head='''        static U stamps17[1600][4];
        U begin17=stamp();
'''
    tail='''            U end17=stamp();
            if(k>=400&&k<2000){
                U *p17=stamps17[k-400];
                p17[0]=end17-begin17;
                p17[1]=end17-flip;
                p17[2]=U(a.z*1024.f);
                p17[3]=pad.getLeftJoyPad().h;
            }
            if(k==2020){
                for(U h17=0;h17<1600;h17++){
                    const U *p17=stamps17[h17];
                    printf("P17 %u %u %u %u %u\\n",400+h17,p17[0],p17[1],p17[2],p17[3]);
                }
                printf("P17 done 1600\\n");
            }
'''
    loc='            continue;\n        }\n        U recording=stamp();\n'
    return [(POST,head+POST),(loc,tail+loc)]


def delivery():
    pulse=Path(__file__).with_name('post_pulse17.inc').read_text('utf-8')
    return queued()+[('int main(){\n',pulse+'int main(){\n'),
        ('            post17::send(media.pending);\n',
         '            post17::report(k,staging,finished-first,interval,event.start,event.done,\n'
         '                event.invalid,event.cancel,event.late,__malloc_max_total_mem,media.pending,flip);\n')]


def apply(units):
    original=units['game.cpp'].decode()
    text=original
    for a,b in delivery():
        assert text.count(a)==1,a
        text=text.replace(a,b)
    units['game.cpp']=text.encode()
    for a,b in reversed(delivery()):
        assert text.count(b)==1,b
        text=text.replace(b,a)
    assert text==original
