using UnityEngine;

namespace Game.Gameplay
{
    /// <summary>The keeper in the yellow raincoat: a wobbling run, a tiptoe, and standing about.</summary>
    public sealed class KeeperView : MonoBehaviour
    {
        [SerializeField] private NightRunner _runner;
        [Tooltip("Bobs and wobbles; its pivot is at the feet.")]
        [SerializeField] private Transform _body;
        [SerializeField] private SpriteRenderer _picture;
        [SerializeField] private ParticleSystem _dust;
        [Tooltip("Faint copy drawn over the lighthouse while the keeper is behind it.")]
        [SerializeField] private SpriteRenderer _ghost;
        [SerializeField] private Vector2 _hiddenArea = new Vector2(1.5f, 2.2f);

        [Header("Frames, drawn facing right")]
        [SerializeField] private Sprite[] _runSide;
        [SerializeField] private Sprite[] _runFront;
        [SerializeField] private Sprite[] _runBack;
        [SerializeField] private Sprite[] _sneak;
        [SerializeField] private Sprite[] _idle;

        [Header("Feel (looks only)")]
        [SerializeField, Min(0)] private float _stepsPerSecond = 5f;
        [SerializeField, Min(0)] private float _sneakStepsPerSecond = 2.6f;
        [SerializeField, Min(0)] private float _bobHeight = 0.1f;
        [SerializeField, Min(0)] private float _wobbleDegrees = 7f;
        [SerializeField, Min(0.1f)] private float _idleSeconds = 2.4f;
        [SerializeField] private Springy _spring = new Springy(260f, 14f);
        [SerializeField] private ElbowRoom _elbowRoom = new ElbowRoom(1.15f, 5f);

        private Gait _shown;
        private float _stride;
        private float _idleTime;

        private void LateUpdate()
        {
            var keeper = _runner.Sim.Keeper;
            var place = Vector2.Lerp(keeper.PreviousPosition, keeper.Position, _runner.Blend);
            transform.position = place + _elbowRoom.Step(place, _runner.Sim.Light.Position, Time.deltaTime);
            if (keeper.Gait != _shown) Enter(keeper.Gait);

            var facing = keeper.Facing;
            var running = _shown == Gait.Run;
            _stride += (running ? _stepsPerSecond : _shown == Gait.Creep ? _sneakStepsPerSecond : 0f) * Time.deltaTime;
            _idleTime += Time.deltaTime;
            if (Mathf.Abs(facing.x) > 0.1f) _picture.flipX = facing.x < 0f;
            _picture.sprite = PickFrame(facing);

            var bob = _shown == Gait.Still ? 0f : Mathf.Abs(Mathf.Sin(_stride * Mathf.PI)) * _bobHeight * (running ? 1f : 0.35f);
            var wobble = _shown == Gait.Still ? 0f : Mathf.Sin(_stride * Mathf.PI) * _wobbleDegrees * (running ? 1f : 0.5f);
            var breath = _shown == Gait.Still ? Mathf.Sin(Time.time * 2.6f) * 0.015f : 0f;
            _body.localPosition = new Vector3(0f, bob);
            _body.localRotation = Quaternion.Euler(0f, 0f, wobble);
            _body.localScale = Springy.Scale(_spring.Step(Time.deltaTime) + breath);
            ShowGhost(keeper.Position - _runner.Data.island.towerPosition);
        }

        private void ShowGhost(Vector2 fromTower)
        {
            _ghost.enabled = fromTower.y > 0f && fromTower.y < _hiddenArea.y && Mathf.Abs(fromTower.x) < _hiddenArea.x;
            if (!_ghost.enabled) return;
            _ghost.sprite = _picture.sprite;
            _ghost.flipX = _picture.flipX;
            _ghost.transform.SetPositionAndRotation(_picture.transform.position, _picture.transform.rotation);
            _ghost.transform.localScale = _body.localScale;
        }

        private void Enter(Gait gait)
        {
            _shown = gait;
            _idleTime = 0f;
            _spring.Kick(gait == Gait.Still ? -2.2f : 1.4f);
            var emission = _dust.emission;
            emission.enabled = gait == Gait.Run;
        }

        private Sprite PickFrame(Vector2 facing)
        {
            if (_shown == Gait.Still)
                return _idle[Mathf.FloorToInt(_idleTime / _idleSeconds) % _idle.Length];
            // Two steps make one full cycle of any set.
            if (_shown == Gait.Creep) return Cycle(_sneak);
            if (Mathf.Abs(facing.x) > 0.45f) return Cycle(_runSide);
            _picture.flipX = false;
            return Cycle(facing.y > 0f ? _runBack : _runFront);
        }

        private Sprite Cycle(Sprite[] frames) => frames[Mathf.FloorToInt(_stride * 0.5f * frames.Length) % frames.Length];
    }
}
