"""Named immutable combat-balance presets; v5 preserves historical replays."""
from dataclasses import dataclass, replace

@dataclass(frozen=True)
class Balance:
    name: str = 'v5'
    pulse_range: float = 220.
    pulse_damage: float = 16
    orbit_damage: float = 14
    orbit_cooldown: float = .8
    orbit_latched_multiplier: float = 1.
    ember_damage: float = 5.
    mine_damage: float = 12.
    rico_base: float = 8.
    rico_scale: float = .04
    scatter_damage: float = 3.85
    rebound_damage: float = 8.
    fuse_damage: float = 22.
    venom_poison_multiplier: float = 1.
    flail_damage: float = 24.
    echo_damage: float = 17.
    silk_damage: float = 9.6
    lance_guard: float = 0.
    turret_period: int = 480
    turret_damage: float = 10.5

V5=Balance()
V6=replace(V5,name='v6',pulse_range=250.,pulse_damage=14.,orbit_damage=18.,orbit_cooldown=.68,orbit_latched_multiplier=.55,ember_damage=6.,mine_damage=11.5,rico_scale=.038,scatter_damage=4.6,rebound_damage=9.2,fuse_damage=20.,venom_poison_multiplier=11/12)
V8=replace(V6,name='v8',rico_base=9.5,rico_scale=.04,flail_damage=24.,echo_damage=17.,rebound_damage=8.8)
V12=replace(V8,name='v12',orbit_damage=20.,lance_guard=.30,turret_period=540)
BALANCES={b.name:b for b in (V5,V6,V8,V12)}
