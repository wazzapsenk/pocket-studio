using System;
using System.Collections.Generic;

namespace Game.Gameplay
{
    public enum NightOutcome { Playing, Won, Lost }

    /// <summary>
    /// The whole night as plain code on a fixed time step: same input, same result. Views only read it.
    /// </summary>
    public sealed class NightSim
    {
        private readonly NightData _data;
        private readonly List<ShipSim> _ships = new List<ShipSim>();
        private float _untilNextShip;
        private float _cowQuietFor;

        public NightSim(NightData data, bool practice)
        {
            _data = data;
            Practice = practice;
            Island = new IslandShape(data.island);
            Keeper = new KeeperSim(data.keeper, Island, data.island.keeperStart);
            Light = new LightSim(data.light, data.beam, Island, data.island.lightStart);
        }

        public bool Practice { get; }
        public IslandShape Island { get; }
        public KeeperSim Keeper { get; }
        public LightSim Light { get; }
        /// <summary>Every ship that has appeared so far.</summary>
        public IReadOnlyList<ShipSim> Ships => _ships;
        public NightOutcome Outcome { get; private set; }
        public float Time { get; private set; }
        public int Wrecks { get; private set; }
        public int ShipsHome { get; private set; }
        public int ShipsToCome => Practice ? 0 : _data.night.ships.Count - _ships.Count;

        public event Action<BoltPlan, Gait> Scared;
        public event Action<ShipSim> ShipAppeared;
        public event Action<ShipSim> ShipRescued;
        public event Action<ShipSim> ShipDocked;
        public event Action<ShipSim> ShipWrecked;
        public event Action CowLit;
        public event Action<NightOutcome> Ended;

        public void Step(float dt, KeeperCommand command)
        {
            if (Outcome != NightOutcome.Playing) return;
            Time += dt;
            Keeper.Step(dt, command);
            if (Light.Step(dt, Keeper, out var scare)) Scared?.Invoke(scare, Keeper.Gait);
            StepCow(dt);
            if (!Practice) StepShips(dt);
        }

        private void StepCow(float dt)
        {
            _cowQuietFor -= dt;
            if (_cowQuietFor > 0f || !Light.Lights(_data.island.cowPosition)) return;
            _cowQuietFor = _data.island.cowCooldown;
            CowLit?.Invoke();
        }

        private void StepShips(float dt)
        {
            for (var i = 0; i < _ships.Count; i++)
            {
                var ship = _ships[i];
                if (!ship.Step(dt, Light, _data.beam)) continue;
                switch (ship.State)
                {
                    case ShipState.Rescued:
                        ShipRescued?.Invoke(ship);
                        break;
                    case ShipState.Docked:
                        ShipsHome++;
                        _untilNextShip = _data.night.gapSeconds;
                        ShipDocked?.Invoke(ship);
                        break;
                    case ShipState.Wrecked:
                        Wrecks++;
                        _untilNextShip = _data.night.gapSeconds;
                        ShipWrecked?.Invoke(ship);
                        if (Wrecks < _data.night.wrecksToLose) break;
                        End(NightOutcome.Lost);
                        return;
                }
            }

            if (_ships.Count > 0 && !_ships[_ships.Count - 1].Finished) return;
            if (ShipsToCome == 0)
            {
                End(NightOutcome.Won);
                return;
            }

            _untilNextShip -= dt;
            if (_untilNextShip > 0f) return;
            var next = _data.night.ships[_ships.Count];
            var appeared = new ShipSim(_ships.Count + 1, next.route, next.warningTime, _data.ship);
            _ships.Add(appeared);
            ShipAppeared?.Invoke(appeared);
        }

        private void End(NightOutcome outcome)
        {
            Outcome = outcome;
            Ended?.Invoke(outcome);
        }
    }
}
