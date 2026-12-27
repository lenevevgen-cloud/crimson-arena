import sys; sys.path.insert(0,"/home/user/crimson-arena")
import pygame; pygame.init(); pygame.display.set_mode((1280,720))
import levels as L
for idx in range(10):
    rt=L.LevelRuntime(idx); mons=[]; boss_seen=False; cleared=False; steps=0
    while steps<20000 and not cleared:
        steps+=1
        cl,bs=rt.update(0.05, mons, 0.0, 0.0, 1280, 720, 640.0, 360.0)
        boss_seen |= bs or any(getattr(m,"mtype","")=="boss" for m in mons)
        mons.clear()   # все монстры убиты в этом кадре
        if cl: cleared=True
    print(f"L{idx+1}: has_boss_waves={[i+1 for i,w in enumerate(rt.level_def.waves) if w.has_boss]} boss_spawned={boss_seen} cleared={cleared} steps={steps}")
