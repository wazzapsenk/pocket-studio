using System;
using Game.Gameplay;
using UnityEngine;

namespace Game.EditorTools.Capture
{
    /// <summary>
    /// The scripted keeper for trailer takes. It only sends the moves a player can send. Give it a new one per night:
    /// it remembers what it is doing.
    /// </summary>
    public sealed class TrailerKeeper
    {
        private const float AimDegrees = 3f;
        private const float ChaseDegrees = 12f;

        private readonly NightData _data;
        private bool _charging;
        private bool _luring;

        public TrailerKeeper(NightData data) => _data = data;

        /// <summary>Lights the rock of the ship that is coming in, as soon as it can.</summary>
        public KeeperCommand Save(NightSim sim) => Save(sim, 0f);

        /// <summary>Gets into place at once, but only scares the light when the ship is this many seconds under way.</summary>
        public KeeperCommand Save(NightSim sim, float waitUntilAge)
        {
            if (_charging && sim.Light.Mood == LightMood.Bolting) return RunAfter(sim);
            var ship = Incoming(sim);
            if (ship == null || sim.Light.Lights(ship.Route.rock)) return Rest();
            return Aim(sim, ship.Route.rock, Age(sim) >= waitUntilAge);
        }

        /// <summary>Walks round until the light stands between the keeper and the target, then runs at it if told to.</summary>
        public KeeperCommand Aim(NightSim sim, Vector2 target, bool charge)
        {
            var light = sim.Light;
            if (light.Mood == LightMood.Bolting) return _charging && charge ? Run(light.Position - sim.Keeper.Position) : default;
            var toLight = light.Position - sim.Keeper.Position;
            var toTarget = target - light.Position;
            var off = Vector2.Angle(toLight, toTarget);
            if (off < AimDegrees || (_charging && off < ChaseDegrees))
            {
                _charging = charge;
                return charge ? Run(toLight) : Face(sim);
            }
            _charging = false;

            var goal = Degrees(-toTarget);
            if (_luring || !CanStandBehind(sim, goal)) return Lure(sim);
            return Circle(sim, goal);
        }

        /// <summary>Keeps running after a bolting light: it can't be scared again until it stops.</summary>
        public static KeeperCommand RunAfter(NightSim sim)
        {
            var toLight = sim.Light.Position - sim.Keeper.Position;
            return toLight.magnitude > 0.5f ? Run(toLight) : default;
        }

        // One careful step turns him round. Further away than the creeping scare, it frightens nobody.
        private KeeperCommand Face(NightSim sim)
        {
            var toLight = sim.Light.Position - sim.Keeper.Position;
            var looksAway = Vector2.Dot(sim.Keeper.Facing, toLight) <= 0f;
            return looksAway && toLight.magnitude > _data.light.creepScareRadius + 0.1f ? new KeeperCommand(toLight, Gait.Creep) : default;
        }

        /// <summary>Straight to a place, without caring about the light.</summary>
        public static KeeperCommand Walk(NightSim sim, Vector2 place, Gait gait = Gait.Run)
        {
            var step = place - sim.Keeper.Position;
            return step.magnitude < 0.12f ? default : new KeeperCommand(step, gait);
        }

        public static KeeperCommand Run(Vector2 direction) => new KeeperCommand(direction, Gait.Run);

        public static ShipSim Incoming(NightSim sim)
        {
            var ships = sim.Ships;
            return ships.Count > 0 && ships[ships.Count - 1].State == ShipState.Incoming ? ships[ships.Count - 1] : null;
        }

        /// <summary>Seconds the incoming ship has been under way, read from how far it has come.</summary>
        public float Age(NightSim sim)
        {
            var ship = Incoming(sim);
            if (ship == null) return -1f;
            var lastSafe = Vector2.MoveTowards(ship.Route.rock, ship.Route.start, _data.ship.lastSafeDistance);
            var done = Vector2.Distance(ship.Route.start, ship.Position) / Vector2.Distance(ship.Route.start, lastSafe);
            return done * _data.night.ships[ship.Number - 1].warningTime;
        }

        private KeeperCommand Rest()
        {
            _charging = _luring = false;
            return default;
        }

        // No room behind it: step back inland, stand still, and let it come off the shore.
        private KeeperCommand Lure(NightSim sim)
        {
            var light = sim.Light.Position;
            _luring = sim.Island.ShoreClearance(light) < 2.6f;
            var inland = new Vector2(-light.x * 0.15f, -0.8f);
            return Walk(sim, inland);
        }

        private KeeperCommand Circle(NightSim sim, float goal)
        {
            var light = sim.Light.Position;
            var from = sim.Keeper.Position - light;
            var radius = Mathf.Clamp(from.magnitude, 1.6f, 3.4f);
            var turn = Mathf.DeltaAngle(Degrees(from), goal);
            var side = Mathf.Sign(turn);
            if (!ArcIsFree(sim, Degrees(from), turn, ref radius))
            {
                var other = turn - 360f * side;
                var otherRadius = Mathf.Clamp(from.magnitude, 1.6f, 3.4f);
                if (ArcIsFree(sim, Degrees(from), other, ref otherRadius))
                {
                    side = -side;
                    radius = otherRadius;
                }
            }
            var tangent = Vector2.Perpendicular(from.normalized) * side;
            var correction = Mathf.Clamp(radius - from.magnitude, -0.4f, 0.4f);
            var gait = Mathf.Abs(turn) < 12f ? Gait.Creep : Gait.Run;
            return new KeeperCommand(tangent + from.normalized * correction, gait);
        }

        private bool CanStandBehind(NightSim sim, float degrees)
        {
            for (var radius = 3.4f; radius >= 1.6f; radius -= 0.3f)
                if (CanStand(sim, sim.Light.Position + Direction(degrees) * radius)) return true;
            return false;
        }

        private bool ArcIsFree(NightSim sim, float start, float turn, ref float radius)
        {
            for (var r = radius; r >= 1.6f; r -= 0.3f)
            {
                var free = true;
                var steps = Mathf.CeilToInt(Mathf.Abs(turn) / 8f);
                for (var i = 1; i <= steps && free; i++)
                    free = CanStand(sim, sim.Light.Position + Direction(start + turn * i / steps) * r);
                if (!free) continue;
                radius = r;
                return true;
            }
            return false;
        }

        private bool CanStand(NightSim sim, Vector2 place) =>
            sim.Island.ShoreClearance(place) > _data.keeper.shoreMargin + 0.05f &&
            Vector2.Distance(place, _data.island.towerPosition) > _data.island.towerRadius + _data.keeper.bodyRadius + 0.05f;

        private static float Degrees(Vector2 direction) => Mathf.Atan2(direction.y, direction.x) * Mathf.Rad2Deg;
        private static Vector2 Direction(float degrees) => new Vector2(Mathf.Cos(degrees * Mathf.Deg2Rad), Mathf.Sin(degrees * Mathf.Deg2Rad));
    }

    /// <summary>One take: who plays, and which moments of the night it runs between.</summary>
    public sealed class TrailerTake
    {
        public string Name;
        /// <summary>Makes a fresh player for one night.</summary>
        public Func<NightData, Func<NightSim, KeeperCommand>> Player;
        /// <summary>The take starts this many seconds before this first becomes true...</summary>
        public Func<NightSim, bool> From;
        public float Lead;
        /// <summary>...and ends this many seconds after this first becomes true.</summary>
        public Func<NightSim, bool> Until;
        public float Tail;
        public bool HasCloseVersion;
        /// <summary>Something the close camera should bring into the picture together with the light; null for nothing.</summary>
        public Func<NightSim, Vector2?> AlsoShow;
        /// <summary>Clouds near this place are left out of the take, so they don't drift over the action.</summary>
        public Vector2? ClearSkyAt;
    }
}
