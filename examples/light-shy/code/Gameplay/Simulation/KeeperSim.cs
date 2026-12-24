using UnityEngine;

namespace Game.Gameplay
{
    public enum Gait { Still, Creep, Run }

    /// <summary>What the player asks for in one step.</summary>
    public readonly struct KeeperCommand
    {
        public readonly Vector2 Direction;
        public readonly Gait Gait;

        public KeeperCommand(Vector2 direction, Gait gait)
        {
            Gait = direction.sqrMagnitude < 1e-6f ? Gait.Still : gait;
            Direction = Gait == Gait.Still ? Vector2.zero : direction.normalized;
        }

        public static KeeperCommand FromKeys(Vector2 keys, bool creep) => new KeeperCommand(keys, creep ? Gait.Creep : Gait.Run);

        public static KeeperCommand FromStick(Vector2 stick, KeeperTuning tuning)
        {
            var push = stick.magnitude;
            if (push < tuning.stickCreepThreshold) return default;
            return new KeeperCommand(stick, push > tuning.stickRunThreshold ? Gait.Run : Gait.Creep);
        }
    }

    /// <summary>The keeper: two exact speeds, instant start and stop.</summary>
    public sealed class KeeperSim
    {
        // Pushing against a wall and hardly getting anywhere is standing still, not approaching.
        private const float BlockedShare = 0.1f;

        private readonly KeeperTuning _tuning;
        private readonly IslandShape _island;

        public KeeperSim(KeeperTuning tuning, IslandShape island, Vector2 position)
        {
            _tuning = tuning;
            _island = island;
            Position = PreviousPosition = position;
        }

        public Vector2 Position { get; private set; }
        public Vector2 PreviousPosition { get; private set; }
        /// <summary>Direction really moved this step; zero when still.</summary>
        public Vector2 MoveDirection { get; private set; }
        public Vector2 Facing { get; private set; } = Vector2.right;
        public Gait Gait { get; private set; }
        public float StillSeconds { get; private set; }

        public void Step(float dt, KeeperCommand command)
        {
            PreviousPosition = Position;
            var length = command.Gait switch { Gait.Run => _tuning.runSpeed, Gait.Creep => _tuning.creepSpeed, _ => 0f } * dt;
            if (length > 0f)
            {
                Facing = command.Direction;
                Position = _island.Slide(Position, command.Direction * length, _tuning.shoreMargin, _tuning.bodyRadius);
            }

            var moved = Position - PreviousPosition;
            if (length > 0f && moved.magnitude > length * BlockedShare)
            {
                MoveDirection = moved.normalized;
                Gait = command.Gait;
                StillSeconds = 0f;
            }
            else
            {
                MoveDirection = Vector2.zero;
                Gait = Gait.Still;
                StillSeconds += dt;
            }
        }
    }
}
