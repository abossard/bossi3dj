"""Exercise the shipping ExprTk expressions with Magic's previous-frame Global reads."""
import math
from pathlib import Path
import struct
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import edm_analysis_magic as edm
import magicproj
import orchard_instrument
import orchard_worlds as worlds


def float32(x):
    return struct.unpack("f",struct.pack("f",x))[0]


class Frames:
    def __init__(self, short=True):
        rows = worlds.rows(short)
        self.state = {name:float32(initial) for name,initial,_,_ in rows}
        self.state["TravelClock"] = 0.
        self.program = [(name,edm.py_code(mods[0][1])) for name,_,_,mods in rows]
        self.program.append(("TravelClock",edm.py_code(orchard_instrument.TRAVEL)))
        self.inputs = dict(WorldSeed=.37,Dt=1/60,MotionSpeed=.67,MotionSwing=.72,RateFactor=1,
                           FreeSpeedMode=1,BeatSeconds=.49,KickDrive=.42,InstrumentPhase=.1,HoldFreeze=0)

    def next(self, **updates):
        self.inputs.update(updates)
        env = {**edm.FUNCS,**self.state,**self.inputs}
        new = {}
        for name,program in self.program:
            env["y"] = self.state[name]
            exec(program,env)
            # Retain double precision only for the independent reference clock.
            new[name] = env["__r"] if name=="TravelClock" else float32(env["__r"])
        self.state = new
        return new


class WorldTravelTests(unittest.TestCase):
    def test_expression_graph_and_first_lane(self):
        builder = magicproj.Builder()
        worlds.add_globals(builder)
        built = builder.build()
        self.assertTrue(all(magicproj.find_global(built,name) is not None for name,_,_,_ in worlds.rows()))
        self.assertEqual(len(worlds.rows()), len(set(row[0] for row in worlds.rows())))
        frame = Frames(short=False)
        for i in range(500):
            state = frame.next(FreeSpeedMode=i%2, InstrumentPhase=(i*.21)%1, RateFactor=(.5,1,2)[i%3])
            self.assertAlmostEqual(state["WorldClockA"],state["TravelClock"],places=4)
            self.assertAlmostEqual(state["WorldSeedA"],.37,places=6)
            self.assertEqual((state["WorldPowerA"],state["WorldPowerB"],state["WorldMix"]), (1,0,0))

    def test_multiple_rollovers_visible_clocks_weights_and_freeze(self):
        frame = Frames()
        seen = {n:0 for n in ("A","B")}
        pre = {n:False for n in ("A","B")}
        freeze_in_overlap = 0
        for i in range(3800):
            old = frame.state
            frozen = 1 if i%137 < 10 else 0
            now = frame.next(HoldFreeze=frozen,RateFactor=(.5,1,2)[(i//80)%3],FreeSpeedMode=(i//271)%2,
                             MotionSpeed=.51+.19*(1+math.sin(i*.003)),InstrumentPhase=(i*.024)%1)
            step = now["TravelClock"] - old["TravelClock"]
            if frozen:
                self.assertEqual(now["WorldClockA"],old["WorldClockA"])
                self.assertEqual(now["WorldClockB"],old["WorldClockB"])
                self.assertEqual(now["WorldMix"],old["WorldMix"])
                if 0<now["WorldMix"]<1:
                    freeze_in_overlap += 1
            self.assertLessEqual(abs(now["WorldMix"]-old["WorldMix"]),
                                 1.50*step/worlds.SHORT.dissolve+1e-5)
            for lane in ("A","B"):
                power = "WorldPower"+lane
                clock = "WorldClock"+lane
                weight = now["WorldMix"] if lane=="B" else 1-now["WorldMix"]
                was = old["WorldMix"] if lane=="B" else 1-old["WorldMix"]
                self.assertTrue(0<=weight<=1)
                self.assertTrue(0<=now[clock]<=2*worlds.SHORT.leg)
                if weight>0:
                    self.assertEqual(now[power],1)
                if now[clock] < old[clock]-1e-5:
                    self.assertEqual((was,weight,old[power],now[power]),(0,0,0,0))
                    seen[lane] += 1
                    pre[lane] = False
                else:
                    self.assertAlmostEqual(now[clock]-old[clock],step,places=5)
                if seen[lane] and now[power] and weight==0:
                    pre[lane] = True
                if seen[lane] and was==0 and weight>0:
                    self.assertTrue(pre[lane], f"{lane} appeared before pre-roll")
                if was>0 and weight>0:
                    self.assertEqual(now["WorldSeed"+lane],old["WorldSeed"+lane])
            self.assertGreaterEqual(now["WorldSite"],0)
            self.assertLess(now["WorldSite"],worlds.SITES)
        self.assertGreater(min(seen.values()),5)
        self.assertGreater(freeze_in_overlap,10)

    def test_manual_seed_moves_visible_lane_continuously_after_roll(self):
        frame = Frames()
        for _ in range(2000):
            if frame.next()["WorldMix"] >= .99999:
                break
        else:
            self.fail("Lane B did not become visible")
        values = [frame.next(HoldFreeze=1,WorldSeed=i/100)["WorldSeedB"] for i in range(101)]
        self.assertTrue(all(0<=v<=1 for v in values))
        self.assertLessEqual(max(abs(b-a) for a,b in zip(values,values[1:])),.010001)
        self.assertGreater(max(values)-min(values),.49)
        self.assertNotEqual(values[1],values[0])

    def test_dune_landscape_handoffs_keep_one_forward_clock(self):
        frame = Frames(short=False)
        moving = dict(Dt=.05,MotionSpeed=1,FreeSpeedMode=1,MotionSwing=0,RateFactor=2)
        frame.next(**moving)
        replacements = crossings = 0
        for _ in range(11000):
            old = frame.state
            now = frame.next()
            step = (now["DuneClock"]-old["DuneClock"]) % worlds.DUNE_PERIOD
            self.assertAlmostEqual(step,.4,delta=.0003)
            crossings += now["DuneClock"]<old["DuneClock"]
            self.assertEqual(now["DuneLap"],crossings)
            for name, hidden in (("DuneSeedA",1),("DuneSeedB",0)):
                if now[name]!=old[name]:
                    self.assertEqual(now["DuneMix"],hidden)
                    self.assertLess(abs(hidden-old["DuneMix"]),.003)
                    replacements += 1
            self.assertLess(abs(now["DuneMix"]-old["DuneMix"]),.044)
            if 0.4<now["DuneMix"]<0.6:
                held = frame.next(HoldFreeze=1)
                for key in ("DuneClock","DuneLap","DuneSeedA","DuneSeedB","DuneMix"):
                    self.assertEqual(held[key],now[key])
                frame.inputs["HoldFreeze"]=0
        self.assertEqual(crossings,1)
        self.assertGreater(replacements,64)

    def test_last_dune_lap_rolls_to_zero_in_sync_with_the_clock(self):
        frame = Frames(short=False)
        frame.state.update(DuneWhole=4095,WorldFraction=.95,DuneClock=4095.95,DuneLap=worlds.SITES-1)
        step = frame.next(FreeSpeedMode=1,MotionSpeed=1,RateFactor=1,MotionSwing=0,Dt=.05)
        self.assertAlmostEqual(step["DuneClock"],.15,places=5)
        self.assertEqual(step["DuneLap"],0)

    def test_smallest_fader_speed_is_not_lost_to_float_roundoff(self):
        frame = Frames(short=False)
        frame.state.update(WorldWhole=1536,WorldFraction=.25,WorldClockA=1536.25,TravelClock=1536.25)
        start = frame.state["WorldClockA"]
        first = frame.next(MotionSpeed=1/127,Dt=1/120,FreeSpeedMode=1,MotionSwing=0)
        self.assertEqual(float32(first["TravelClock"]),start)
        for _ in range(1800):
            last = frame.next()
        self.assertGreater(last["WorldClockA"],start+.003)
        self.assertAlmostEqual(last["WorldClockA"],last["TravelClock"],delta=.00012)

    def test_maximum_transport_step_and_site_wrap(self):
        frame = Frames()
        # The fastest legal TRAVEL step still leaves one dark frame before power
        # and one powered pre-roll frame before any contribution to the image.
        frame.state.update(WorldWhole=7,WorldFraction=.99999,WorldSite=worlds.SITES-1)
        options = dict(Dt=.05,MotionSpeed=1.,RateFactor=2.,FreeSpeedMode=0,BeatSeconds=.28,
                       MotionSwing=1.,InstrumentPhase=.25)
        first = frame.next(**options)
        self.assertEqual(first["WorldSite"],worlds.STRIDE-1)
        self.assertEqual((first["WorldPowerB"],first["WorldMix"]), (0,0))
        second = frame.next()
        self.assertEqual((second["WorldPowerB"],second["WorldMix"]), (1,0))
        self.assertGreater(frame.next()["WorldMix"],0)
        self.assertEqual(math.gcd(worlds.SITES,worlds.STRIDE),1)
        self.assertLess(worlds.SITES+worlds.STRIDE,2**24)


if __name__ == "__main__":
    unittest.main()
