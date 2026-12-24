using UnityEngine;

namespace Game.Gameplay.Tests
{
    /// <summary>
    /// Plays the night by the player's own rules: get behind the light, rush, lure it off the shore when stuck.
    /// Proves the night can be won, and can drive NightRunner.CommandSource in Play mode.
    /// </summary>
    public sealed class AutoKeeper
    {
        private const float BehindDistance = 2.6f;
        private readonly NightData _data;
        private bool _charging;

        public AutoKeeper(NightData data) => _data = data;

        public KeeperCommand Decide(NightSim sim)
        {
            var ships = sim.Ships;
            if (ships.Count == 0) return default;
            var ship = ships[ships.Count - 1];
            var light = sim.Light;
            var keeper = sim.Keeper.Position;
            if (ship.State != ShipState.Incoming || light.Lights(ship.Route.rock)) return Stop();
            if (light.Mood == LightMood.Bolting) return default;

            var toRock = (ship.Route.rock - light.Position).normalized;
            var toLight = light.Position - keeper;
            var aim = Vector2.Angle(toLight, toRock);
            if (aim < 5f || (_charging && aim < 9f))
            {
                _charging = true;
                return new KeeperCommand(toLight, Gait.Run);
            }
            _charging = false;

            var behind = light.Position - toRock * BehindDistance;
            if (!CanStand(sim, behind))
            {
                // No room behind it: stand inland and wait for it to come off the shore.
                var inland = light.Position + (_data.island.keeperStart * 0.3f - light.Position).normalized * 5f;
                return Vector2.Distance(keeper, light.Position) > 4f || light.Mood == LightMood.Calm ? default : GoTo(sim, inland);
            }
            return GoTo(sim, behind);
        }

        private KeeperCommand Stop()
        {
            _charging = false;
            return default;
        }

        private bool CanStand(NightSim sim, Vector2 point) =>
            sim.Island.ShoreClearance(point) > _data.keeper.shoreMargin + 0.05f &&
            Vector2.Distance(point, _data.island.towerPosition) > _data.island.towerRadius + _data.keeper.bodyRadius + 0.05f;

        private KeeperCommand GoTo(NightSim sim, Vector2 target)
        {
            var keeper = sim.Keeper.Position;
            var step = target - keeper;
            if (step.magnitude < 0.1f) return default;
            var toLight = sim.Light.Position - keeper;
            // Walk round the light instead of at it.
            if (toLight.magnitude < _data.light.runScareRadius + 0.2f && Vector2.Angle(step, toLight) < _data.light.approachAngle + 10f)
            {
                var side = Vector2.Perpendicular(toLight).normalized;
                step = side * (Vector2.Dot(side, step) >= 0f ? 1f : -1f) - toLight.normalized * 0.1f;
            }
            return new KeeperCommand(step, Gait.Run);
        }
    }
}
