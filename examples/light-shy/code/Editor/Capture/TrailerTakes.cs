using System;
using System.Collections.Generic;
using System.Linq;
using Game.Gameplay;
using UnityEngine;

namespace Game.EditorTools.Capture
{
    /// <summary>The shot list for the short trailer.</summary>
    public static class TrailerTakes
    {
        public static IReadOnlyList<TrailerTake> All => new[]
        {
            new TrailerTake
            {
                Name = "01_calm",
                Player = _ => Calm(),
                From = sim => sim.Keeper.StillSeconds > 1f,
                Lead = 1f,
                Until = sim => sim.Keeper.StillSeconds > 1f && Vector2.Distance(sim.Light.Position, sim.Keeper.Position) < 2.51f,
                Tail = 4.5f,
            },
            new TrailerTake
            {
                Name = "02_chase",
                Player = Chase,
                From = sim => sim.Time > 5f && sim.Light.BeamOn,
                Lead = 1.6f,
                Until = sim => sim.ShipsHome == 1,
                Tail = 0.8f,
                HasCloseVersion = true,
            },
            new TrailerTake
            {
                Name = "03_wrong_way",
                Player = WrongWay,
                From = sim => sim.Ships.Count == 3 && sim.Light.BeamOn && NearRock(sim.Ships[2], 1.5f),
                Lead = 2.2f,
                Until = sim => sim.Wrecks == 1,
                Tail = 2.9f, // the next ship appears after 3 seconds
                HasCloseVersion = true,
                AlsoShow = sim => sim.Ships.Count == 3 && sim.Light.BeamOn && NearRock(sim.Ships[2], 1.12f) || sim.Wrecks == 1
                    ? sim.Ships[2].Position : (Vector2?)null,
            },
            new TrailerTake
            {
                Name = "04_slip_past",
                Player = SlipPast,
                From = sim => sim.Light.BeamOn,
                Lead = 1f,
                Until = sim => sim.Time > 6f && sim.Light.Mood == LightMood.Wary && sim.Light.Direction.x > 0.5f,
                Tail = 2.3f,
                HasCloseVersion = true,
            },
            new TrailerTake
            {
                Name = "05_save_north_east",
                Player = data =>
                {
                    var keeper = new TrailerKeeper(data);
                    // For the fourth ship he first draws the light to the middle, clear of the lighthouse.
                    return sim => sim.Ships.Count == 4 && keeper.Age(sim) >= 0f && keeper.Age(sim) < 6f
                        ? TrailerKeeper.Walk(sim, new Vector2(3.4f, -1.8f))
                        : keeper.Save(sim, sim.Ships.Count == 4 ? 12f : 0f);
                },
                From = sim => sim.Ships.Count == 4 && sim.Light.BeamOn,
                Lead = 1.5f,
                Until = sim => sim.Ships.Count == 4 && sim.Ships[3].State == ShipState.Docked,
                Tail = 1f,
                ClearSkyAt = new Vector2(6.5f, 7.5f),
            },
            new TrailerTake
            {
                Name = "06_win_at_dawn",
                Player = data => new TrailerKeeper(data).Save,
                From = sim => sim.Outcome == NightOutcome.Won,
                Lead = 3f,
                Until = sim => sim.Outcome == NightOutcome.Won,
                Tail = 5f,
            },
        };

        public static TrailerTake Find(string name) => All.First(take => take.Name == name);

        // Walks off to the shore and stands still. After a while the light comes after him.
        private static Func<NightSim, KeeperCommand> Calm() => sim => TrailerKeeper.Walk(sim, new Vector2(-6f, -0.6f));

        // Backs off, lets it come near, and charges when the ship is well in view.
        private static Func<NightSim, KeeperCommand> Chase(NightData data)
        {
            var keeper = new TrailerKeeper(data);
            return sim => sim.Ships.Count == 1 && keeper.Age(sim) < 16f && sim.Ships[0].State == ShipState.Incoming
                ? TrailerKeeper.Walk(sim, new Vector2(-6f, 0f))
                : keeper.Save(sim);
        }

        // Saves two ships, then scares the light into the cow just before the third one reaches its rock.
        private static Func<NightSim, KeeperCommand> WrongWay(NightData data)
        {
            var keeper = new TrailerKeeper(data);
            var done = false;
            return sim =>
            {
                if (sim.Ships.Count < 3) return keeper.Save(sim);
                var age = keeper.Age(sim);
                done |= age > 16f && sim.Light.BeamOn;
                if (done || age < 0f) return sim.Light.Mood == LightMood.Bolting ? TrailerKeeper.RunAfter(sim) : default;
                return age < 6f
                    ? TrailerKeeper.Walk(sim, new Vector2(1.2f, 0.4f))
                    : keeper.Aim(sim, data.island.cowPosition, age > 17.9f);
            };
        }

        // Chases it to the west shore, corners it, catches his breath, and tries once more.
        private static Func<NightSim, KeeperCommand> SlipPast(NightData data)
        {
            var keeper = new TrailerKeeper(data);
            var cornered = -1f;
            var slipped = false;
            var turned = 0;
            return sim =>
            {
                var light = sim.Light;
                var toLight = light.Position - sim.Keeper.Position;
                var pinned = sim.Island.ShoreClearance(light.Position) < data.light.shoreMargin + 0.05f;
                slipped |= cornered >= 0f && light.Mood == LightMood.Bolting;
                if (slipped)
                    // Too late: he looks round after it.
                    return light.Mood == LightMood.Wary && turned++ < 6 ? new KeeperCommand(toLight, Gait.Creep) : default;

                if (cornered < 0f && pinned && light.Mood == LightMood.Wary && WouldCorner(sim) && toLight.magnitude < 3.2f)
                    cornered = sim.Time;
                if (cornered >= 0f) return sim.Time < cornered + 0.8f ? default : TrailerKeeper.Run(toLight);
                return keeper.Aim(sim, new Vector2(-10.5f, 0f), sim.Time > 5f);
            };
        }

        private static bool NearRock(ShipSim ship, float distance) => Vector2.Distance(ship.Position, ship.Route.rock) < distance;

        // The plan turns round once it has been cornered: the next scare would be the slip.
        private static bool WouldCorner(NightSim sim) => sim.Light.Plan(sim.Keeper, Gait.Run).SlipsPast;
    }
}
