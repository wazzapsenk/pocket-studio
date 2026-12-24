using System.Collections.Generic;
using System.Linq;
using NUnit.Framework;
using UnityEditor;
using UnityEngine;

namespace Game.Gameplay.Tests
{
    /// <summary>The checks of DESIGN.md 10.2, run on the real data assets.</summary>
    public sealed class NightRulesTests
    {
        private const float Dt = 0.02f;
        private const float Epsilon = 0.005f;

        private readonly List<Object> _copies = new List<Object>();
        private NightData _data;

        [SetUp]
        public void SetUp()
        {
            _data = new NightData
            {
                night = Copy<Night>("Night01"),
                island = Copy<IslandLayout>("IslandLayout"),
                light = Copy<LightTuning>("LightTuning"),
                beam = Copy<BeamTuning>("BeamTuning"),
                keeper = Copy<KeeperTuning>("KeeperTuning"),
                ship = Copy<ShipTuning>("ShipTuning"),
            };
        }

        [TearDown]
        public void TearDown()
        {
            _copies.ForEach(Object.DestroyImmediate);
            _copies.Clear();
        }

        // ---- Check 1

        [Test]
        public void StandingStill_NeverScaresTheLight([Values(0f, 0.5f, 1.5f, 3f)] float distance)
        {
            var sim = Place(keeper: new Vector2(-distance, -1f), light: new Vector2(0f, -1f), practice: true);
            var scares = CountScares(sim);
            Run(sim, 20f, _ => default);
            Assert.That(scares(), Is.Zero);
        }

        [Test]
        public void CirclingAtThreeUnits_NeverScaresTheLight([Values(Gait.Run, Gait.Creep)] Gait gait, [Values(1f, -1f)] float turn)
        {
            var centre = new Vector2(0f, -1f);
            var sim = Place(keeper: centre + Vector2.left * 3f, light: centre, practice: true);
            var scares = CountScares(sim);
            var length = (gait == Gait.Run ? _data.keeper.runSpeed : _data.keeper.creepSpeed) * Dt;
            Run(sim, 30f, s =>
            {
                var from = s.Keeper.Position - centre;
                var next = centre + (Vector2)(Quaternion.Euler(0, 0, turn * length / 3f * Mathf.Rad2Deg) * from).normalized * 3f;
                return new KeeperCommand(next - s.Keeper.Position, gait);
            });
            Assert.That(scares(), Is.Zero);
            Assert.That(sim.Light.Position, Is.EqualTo(centre));
        }

        // ---- Check 2

        [Test]
        public void SameApproachTenTimes_EndsInTheSamePlaceAndDirection()
        {
            var ends = Enumerable.Range(0, 10).Select(_ =>
            {
                var sim = new NightSim(_data, true);
                Run(sim, 6f, s => new KeeperCommand(new Vector2(1f, Mathf.Sin(s.Time * 2f) * 0.4f), s.Time < 1f ? Gait.Creep : Gait.Run));
                return (sim.Light.Position, sim.Light.Direction);
            }).ToList();

            Assert.That(ends[0].Position, Is.Not.EqualTo(_data.island.lightStart), "the approach should have scared it");
            foreach (var end in ends)
            {
                Assert.That(Vector2.Distance(end.Position, ends[0].Position), Is.LessThan(0.05f));
                Assert.That(Vector2.Angle(end.Direction, ends[0].Direction), Is.LessThan(1f));
            }
        }

        // ---- Check 3

        [Test]
        public void LightNeverEntersTheSeaOrTheTower_WhateverTheKeeperDoes([NUnit.Framework.Range(1, 20)] int seed)
        {
            var random = new System.Random(seed);
            var sim = new NightSim(_data, true);
            var command = default(KeeperCommand);
            var untilChange = 0;
            for (var i = 0; i < 15000; i++)
            {
                if (untilChange-- <= 0)
                {
                    untilChange = random.Next(5, 80);
                    var chase = random.NextDouble() < 0.6;
                    var angle = random.NextDouble() * Mathf.PI * 2f;
                    var direction = chase ? sim.Light.Position - sim.Keeper.Position : new Vector2(Mathf.Cos((float)angle), Mathf.Sin((float)angle));
                    command = new KeeperCommand(direction, (Gait)random.Next(0, 3));
                }
                sim.Step(Dt, command);
                Assert.That(sim.Island.ShoreClearance(sim.Light.Position), Is.GreaterThan(_data.light.shoreMargin - Epsilon), $"step {i}");
                Assert.That(Vector2.Distance(sim.Light.Position, _data.island.towerPosition),
                    Is.GreaterThan(_data.island.towerRadius + _data.light.bodyRadius - Epsilon), $"step {i}");
                Assert.That(sim.Island.ShoreClearance(sim.Keeper.Position), Is.GreaterThan(_data.keeper.shoreMargin - Epsilon), $"step {i}");
            }
        }

        [Test]
        public void SecondCorneredScareInARow_AlwaysSlipsPast([NUnit.Framework.Range(0, 345, 15)] int degrees)
        {
            // Light pinned at the shore in every direction, keeper running at it from inland.
            var outward = (Vector2)(Quaternion.Euler(0, 0, degrees) * Vector2.right);
            var shape = new IslandShape(_data.island);
            var start = new Vector2(0f, -0.5f);
            var light = start + outward * shape.Travel(start, outward, 20f, _data.light.shoreMargin, _data.light.bodyRadius);
            var sim = Place(keeper: light - outward * 3f, light: light, practice: true);
            var plans = new List<BoltPlan>();
            var keeperAtSlip = Vector2.zero;
            sim.Scared += (plan, _) =>
            {
                plans.Add(plan);
                keeperAtSlip = sim.Keeper.Position;
            };
            for (var i = 0; i < 100 && plans.Count < 2; i++)
                sim.Step(Dt, plans.Count == 0 || Vector2.Distance(sim.Keeper.Position, light) > 1f ? new KeeperCommand(outward, Gait.Run) : new KeeperCommand(outward, Gait.Creep));

            Assert.That(plans.Count, Is.EqualTo(2));
            Assert.That(plans[0].Cornered, Is.True);
            Assert.That(plans[1].SlipsPast, Is.True);
            Run(sim, 1f, _ => default);
            Assert.That(Vector2.Dot(sim.Light.Position - keeperAtSlip, outward), Is.LessThan(0f), "it should end on the other side of the keeper");
        }

        // ---- Check 4

        [TestCase(1.50f, ShipState.Docked)]
        [TestCase(1.48f, ShipState.Wrecked)]
        public void ShipIsSaved_OnlyWhenItsRockWasLitLongEnough(float litFor, ShipState expected)
        {
            _data.light.waryTime = litFor - Dt * 0.5f; // between two steps, so rounding can't add one
            var ship = PlayOneShip(20f, scaresWanted: 1);
            Assert.That(ship.LitSeconds, Is.EqualTo(litFor).Within(0.001f));
            Assert.That(ship.State, Is.EqualTo(expected));
        }

        [Test]
        public void LitTimeAddsUpOverSeveralScares()
        {
            _data.light.waryTime = 0.76f;
            Assert.That(PlayOneShip(20f, scaresWanted: 1).State, Is.EqualTo(ShipState.Wrecked));
            Assert.That(PlayOneShip(20f, scaresWanted: 2).State, Is.EqualTo(ShipState.Docked));
        }

        [Test]
        public void RingFullAtTheLastSafePoint_SavesTheShip()
        {
            _data.light.waryTime = 100f;
            var sim = OneShipNight(20f);
            var rescuedAt = 0f;
            sim.ShipRescued += _ => rescuedAt = sim.Time;
            Run(sim, 10f, _ => new KeeperCommand(Vector2.right, sim.Light.BeamOn ? Gait.Still : Gait.Run));
            Assert.That(rescuedAt, Is.GreaterThan(0f));

            // The ship appears at the end of the first step, so its own clock is one step behind.
            Assert.That(PlayOneShip(rescuedAt - Dt, 1).State, Is.EqualTo(ShipState.Docked));
            var late = PlayOneShip(rescuedAt - Dt * 2f, 1);
            Assert.That(late.State, Is.EqualTo(ShipState.Wrecked));
            Assert.That(late.Cause, Is.EqualTo(WreckCause.TooLate));
        }

        // ---- Check 5

        [Test]
        public void DoingNothing_LosesAtTheThirdShip()
        {
            var sim = new NightSim(_data, false);
            Run(sim, 300f, _ => default);
            Assert.That(sim.Outcome, Is.EqualTo(NightOutcome.Lost));
            Assert.That(sim.Ships.Count, Is.EqualTo(3));
            Assert.That(sim.Wrecks, Is.EqualTo(3));
            Assert.That(sim.Ships.Select(s => s.Cause), Is.All.EqualTo(WreckCause.BeamOff));
        }

        // ---- Check 6 (TooLate is covered by the last-safe-point test)

        [Test]
        public void WreckCause_OutOfReach()
        {
            _data.light.waryTime = 100f;
            _data.island.lightStart = new Vector2(0f, 0f);
            _data.island.keeperStart = new Vector2(-2f, 0f);
            Assert.That(CauseAfterOneScare(Vector2.right, Gait.Creep), Is.EqualTo(WreckCause.OutOfReach));
        }

        [Test]
        public void WreckCause_FarAwayAndAimedWrong_IsWrongDirection()
        {
            _data.light.waryTime = 100f;
            _data.island.lightStart = new Vector2(-6f, 0f);
            _data.island.keeperStart = new Vector2(-3f, 0f);
            Assert.That(CauseAfterOneScare(Vector2.left, Gait.Run), Is.EqualTo(WreckCause.WrongDirection));
        }

        [Test]
        public void WreckCause_WrongDirection()
        {
            _data.light.waryTime = 100f;
            _data.island.lightStart = new Vector2(5f, 0f);
            _data.island.keeperStart = new Vector2(6.5f, 0f);
            Assert.That(CauseAfterOneScare(Vector2.left, Gait.Creep), Is.EqualTo(WreckCause.WrongDirection));
        }

        // ---- The night as a whole

        [Test]
        public void ScriptedKeeper_CanWinTheNight()
        {
            var sim = new NightSim(_data, false);
            var keeper = new AutoKeeper(_data);
            Run(sim, 300f, keeper.Decide);
            TestContext.WriteLine($"home {sim.ShipsHome}, wrecks {sim.Wrecks}, {sim.Time:0} s");
            foreach (var ship in sim.Ships) TestContext.WriteLine($"{ship.Number} {ship.Route.label} {ship.State} lit {ship.LitSeconds:0.00} {ship.Cause}");
            Assert.That(sim.Outcome, Is.EqualTo(NightOutcome.Won));
            Assert.That(sim.Ships.Count, Is.EqualTo(8));
            Assert.That(sim.ShipsHome + sim.Wrecks, Is.EqualTo(8));
            Assert.That(sim.Time, Is.LessThan(250f));
        }

        [Test]
        public void Practice_HasNoShipsAndNeverEnds()
        {
            var sim = new NightSim(_data, true);
            Run(sim, 120f, _ => default);
            Assert.That(sim.Ships, Is.Empty);
            Assert.That(sim.Outcome, Is.EqualTo(NightOutcome.Playing));
        }

        [Test]
        public void LightComesCloser_WhenTheKeeperStandsStill()
        {
            var sim = Place(keeper: new Vector2(-4f, -1f), light: new Vector2(4f, -1f), practice: true);
            Run(sim, 8f, _ => default);
            Assert.That(Vector2.Distance(sim.Light.Position, sim.Keeper.Position), Is.EqualTo(_data.light.returnStopDistance).Within(0.01f));
        }

        [TestCase(0.1f, Gait.Still)]
        [TestCase(0.4f, Gait.Creep)]
        [TestCase(0.9f, Gait.Run)]
        public void StickPush_PicksTheGait(float push, Gait expected) =>
            Assert.That(KeeperCommand.FromStick(Vector2.up * push, _data.keeper).Gait, Is.EqualTo(expected));

        // ---- Helpers

        private T Copy<T>(string name) where T : ScriptableObject
        {
            var asset = AssetDatabase.LoadAssetAtPath<T>($"Assets/_Game/Gameplay/Data/{name}.asset");
            Assert.That(asset, Is.Not.Null, name);
            var copy = Object.Instantiate(asset);
            _copies.Add(copy);
            return copy;
        }

        private NightSim Place(Vector2 keeper, Vector2 light, bool practice)
        {
            _data.island.keeperStart = keeper;
            _data.island.lightStart = light;
            return new NightSim(_data, practice);
        }

        private static void Run(NightSim sim, float seconds, System.Func<NightSim, KeeperCommand> play)
        {
            for (var i = 0; i < Mathf.RoundToInt(seconds / Dt); i++) sim.Step(Dt, play(sim));
        }

        private static System.Func<int> CountScares(NightSim sim)
        {
            var count = 0;
            sim.Scared += (_, _) => count++;
            return () => count;
        }

        // Light pinned at the east shore, keeper to its west: every scare only turns the beam onto the east rock.
        private NightSim OneShipNight(float warningTime)
        {
            var east = _data.island.routes.First(r => r.label == "East");
            _data.night.ships = new List<Night.Ship> { new Night.Ship { route = east, warningTime = warningTime } };
            return Place(keeper: new Vector2(2.5f, 0f), light: new Vector2(6.3f, 0f), practice: false);
        }

        private ShipSim PlayOneShip(float warningTime, int scaresWanted)
        {
            var sim = OneShipNight(warningTime);
            var scares = CountScares(sim);
            Run(sim, 40f, s => new KeeperCommand(Vector2.right, scares() < scaresWanted && s.Light.Mood == LightMood.Calm ? Gait.Run : Gait.Still));
            Assert.That(scares(), Is.EqualTo(scaresWanted));
            return sim.Ships[0];
        }

        private WreckCause CauseAfterOneScare(Vector2 direction, Gait gait)
        {
            var sim = new NightSim(_data, false);
            Run(sim, 40f, s => new KeeperCommand(direction, s.Light.BeamOn ? Gait.Still : gait));
            Assert.That(sim.Ships[0].State, Is.EqualTo(ShipState.Wrecked));
            return sim.Ships[0].Cause;
        }
    }
}
