using System.Collections.Generic;
using UnityEngine;

namespace Game.Gameplay
{
    public enum ShipState { Incoming, Rescued, Docked, Wrecked }

    public enum WreckCause { BeamOff, OutOfReach, WrongDirection, TooLate }

    /// <summary>One ship on its route (DESIGN.md 5.2).</summary>
    public sealed class ShipSim
    {
        // Many small time steps never add up to exactly the target; this keeps "1.5 s" meaning 1.5 s.
        private const float TimeTolerance = 0.0005f;
        private const int DetourPoints = 24;

        private readonly ShipTuning _tuning;
        private readonly float _warningTime;
        private readonly Vector2 _lastSafePoint;
        private readonly List<Vector2> _detour = new List<Vector2>(DetourPoints);
        private float _elapsed;
        private int _nextPoint;

        public ShipSim(int number, Route route, float warningTime, ShipTuning tuning)
        {
            Number = number;
            Route = route;
            _warningTime = warningTime;
            _tuning = tuning;
            _lastSafePoint = Vector2.MoveTowards(route.rock, route.start, tuning.lastSafeDistance);
            Position = PreviousPosition = route.start;
            Heading = (route.rock - route.start).normalized;
        }

        /// <summary>1 for the first ship of the night.</summary>
        public int Number { get; }
        public Route Route { get; }
        public ShipState State { get; private set; }
        public WreckCause Cause { get; private set; }
        public Vector2 Position { get; private set; }
        public Vector2 PreviousPosition { get; private set; }
        public Vector2 Heading { get; private set; }
        public float LitSeconds { get; private set; }
        public bool Finished => State == ShipState.Docked || State == ShipState.Wrecked;

        /// <summary>Returns true when the state changed in this step.</summary>
        public bool Step(float dt, LightSim light, BeamTuning beam)
        {
            PreviousPosition = Position;
            if (State == ShipState.Incoming) return StepIncoming(dt, light, beam);
            return State == ShipState.Rescued && StepRescued(dt);
        }

        private bool StepIncoming(float dt, LightSim light, BeamTuning beam)
        {
            _elapsed += dt;
            Position = Vector2.Lerp(Route.start, _lastSafePoint, _elapsed / _warningTime);
            if (light.Lights(Route.rock)) LitSeconds += dt;

            // The ring is checked first: filling it at the very last moment still saves the ship.
            if (LitSeconds >= beam.litSecondsNeeded - TimeTolerance)
            {
                State = ShipState.Rescued;
                PlanDetour();
                return true;
            }

            if (_elapsed < _warningTime - TimeTolerance) return false;
            State = ShipState.Wrecked;
            Cause = FindCause(light);
            return true;
        }

        private WreckCause FindCause(LightSim light)
        {
            if (!light.BeamOn) return WreckCause.BeamOff;
            if (!light.AimsAt(Route.rock)) return WreckCause.WrongDirection;
            return light.Lights(Route.rock) ? WreckCause.TooLate : WreckCause.OutOfReach;
        }

        private void PlanDetour()
        {
            var side = Vector2.Perpendicular(Heading) * _tuning.detourWidth;
            var rockShare = Vector2.Distance(Position, Route.rock) /
                            (Vector2.Distance(Position, Route.rock) + Vector2.Distance(Route.rock, Route.jetty));
            for (var i = 1; i <= DetourPoints; i++)
            {
                var share = i / (float)DetourPoints;
                var toRock = share < rockShare ? share / rockShare : (1f - share) / (1f - rockShare);
                var straight = share < rockShare
                    ? Vector2.Lerp(Position, Route.rock, share / rockShare)
                    : Vector2.Lerp(Route.rock, Route.jetty, (share - rockShare) / (1f - rockShare));
                _detour.Add(straight + side * Mathf.SmoothStep(0f, 1f, toRock));
            }
        }

        private bool StepRescued(float dt)
        {
            var left = _tuning.rescuedSpeed * dt;
            while (_nextPoint < _detour.Count)
            {
                var toNext = _detour[_nextPoint] - Position;
                if (toNext.sqrMagnitude > 1e-8f) Heading = toNext.normalized;
                if (toNext.magnitude > left)
                {
                    Position += Heading * left;
                    return false;
                }
                left -= toNext.magnitude;
                Position = _detour[_nextPoint++];
            }
            State = ShipState.Docked;
            return true;
        }
    }
}
