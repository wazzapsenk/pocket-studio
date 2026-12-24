using UnityEngine;

namespace Game.Gameplay
{
    public enum LightMood { Calm, Bolting, Wary }

    /// <summary>What one scare does. The same plan drives the warning tail and the bolt itself.</summary>
    public readonly struct BoltPlan
    {
        public readonly Vector2 Direction;
        public readonly float Distance;
        public readonly float Speed;
        /// <summary>Blocked for the first time: it stays put and only turns.</summary>
        public readonly bool Cornered;
        /// <summary>Blocked for the second time in a row: it runs at and past the keeper.</summary>
        public readonly bool SlipsPast;

        public BoltPlan(Vector2 direction, float distance, float speed, bool cornered, bool slipsPast)
        {
            Direction = direction;
            Distance = distance;
            Speed = speed;
            Cornered = cornered;
            SlipsPast = slipsPast;
        }
    }

    /// <summary>The runaway light: rules 1 to 7 of DESIGN.md 4.3. No randomness anywhere.</summary>
    public sealed class LightSim
    {
        private readonly LightTuning _tuning;
        private readonly BeamTuning _beam;
        private readonly IslandShape _island;

        private Vector2 _boltStart;
        private BoltPlan _bolt;
        private float _boltProgress;
        private float _rescareLeft;
        private float _waryLeft;
        private int _corneredCount;

        public LightSim(LightTuning tuning, BeamTuning beam, IslandShape island, Vector2 position)
        {
            _tuning = tuning;
            _beam = beam;
            _island = island;
            Position = PreviousPosition = position;
        }

        public Vector2 Position { get; private set; }
        public Vector2 PreviousPosition { get; private set; }
        public LightMood Mood { get; private set; }
        /// <summary>Where the beam points, or would point.</summary>
        public Vector2 Direction { get; private set; } = Vector2.right;
        public bool BeamOn => Mood != LightMood.Calm;

        /// <summary>Returns true and the plan when the keeper scares the light in this step.</summary>
        public bool Step(float dt, KeeperSim keeper, out BoltPlan scare)
        {
            PreviousPosition = Position;
            scare = default;

            if (Mood == LightMood.Bolting)
            {
                _boltProgress += _bolt.Speed * dt;
                Position = _boltStart + _bolt.Direction * Mathf.Min(_boltProgress, _bolt.Distance);
                if (_boltProgress >= _bolt.Distance) BecomeWary();
                return false;
            }

            _rescareLeft -= dt;
            if (_rescareLeft <= 0f && IsScaredBy(keeper))
            {
                scare = Plan(keeper, keeper.Gait);
                Begin(scare);
                return true;
            }

            if (Mood == LightMood.Wary)
            {
                _waryLeft -= dt;
                if (_waryLeft <= 0f)
                {
                    Mood = LightMood.Calm;
                    _corneredCount = 0;
                }
                return false;
            }

            if (keeper.StillSeconds >= _tuning.stillTime) ComeCloser(dt, keeper.Position);
            return false;
        }

        /// <summary>Rule 1: moving toward it from close enough.</summary>
        public bool IsScaredBy(KeeperSim keeper)
        {
            if (keeper.Gait == Gait.Still) return false;
            var toLight = Position - keeper.Position;
            var radius = keeper.Gait == Gait.Run ? _tuning.runScareRadius : _tuning.creepScareRadius;
            if (toLight.magnitude > radius) return false;
            return SameSpot(toLight) || Vector2.Angle(keeper.MoveDirection, toLight) <= _tuning.approachAngle;
        }

        /// <summary>Rules 2, 4 and 5: exactly what a scare from here would do.</summary>
        public BoltPlan Plan(KeeperSim keeper, Gait gait)
        {
            var away = Position - keeper.Position;
            away = SameSpot(away) ? (keeper.Gait == Gait.Still ? keeper.Facing : keeper.MoveDirection) : away.normalized;

            var running = gait != Gait.Creep;
            var distance = Travel(away, running ? _tuning.runBoltDistance : _tuning.creepBoltDistance);
            if (distance >= _tuning.corneredMoveLimit)
                return new BoltPlan(away, distance, running ? _tuning.runBoltSpeed : _tuning.creepBoltSpeed, false, false);
            if (_corneredCount == 0)
                return new BoltPlan(away, 0f, 0f, true, false);
            return new BoltPlan(-away, Travel(-away, _tuning.runBoltDistance), _tuning.runBoltSpeed, false, true);
        }

        /// <summary>Is this point inside the beam, with the beam on?</summary>
        public bool Lights(Vector2 point) => AimsAt(point) && Vector2.Distance(point, Position) <= _beam.length;

        /// <summary>Is the beam on and pointing at this point, however far away it is?</summary>
        public bool AimsAt(Vector2 point)
        {
            var toPoint = point - Position;
            return BeamOn && (SameSpot(toPoint) || Vector2.Angle(Direction, toPoint) <= _beam.halfAngle);
        }

        private void Begin(BoltPlan plan)
        {
            Direction = plan.Direction;
            if (plan.Cornered)
            {
                _corneredCount++;
                BecomeWary();
                return;
            }

            _corneredCount = 0;
            _bolt = plan;
            _boltStart = Position;
            _boltProgress = 0f;
            Mood = LightMood.Bolting;
        }

        private void BecomeWary()
        {
            Mood = LightMood.Wary;
            _waryLeft = _tuning.waryTime;
            _rescareLeft = _tuning.rescareDelay;
        }

        private void ComeCloser(float dt, Vector2 keeper)
        {
            var toKeeper = keeper - Position;
            var gap = toKeeper.magnitude - _tuning.returnStopDistance;
            if (gap <= 0f) return;
            var direction = toKeeper.normalized;
            Position += direction * Travel(direction, Mathf.Min(gap, _tuning.returnSpeed * dt));
        }

        private float Travel(Vector2 direction, float distance) =>
            _island.Travel(Position, direction, distance, _tuning.shoreMargin, _tuning.bodyRadius);

        private static bool SameSpot(Vector2 offset) => offset.sqrMagnitude < 1e-8f;
    }
}
