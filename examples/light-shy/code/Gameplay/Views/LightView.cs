using UnityEngine;
using UnityEngine.Rendering.Universal;

namespace Game.Gameplay
{
    /// <summary>The runaway light. Shows its mood with painted faces, squash and stretch, sparks, and how brightly it burns.</summary>
    public sealed class LightView : MonoBehaviour
    {
        [SerializeField] private NightRunner _runner;
        [Tooltip("Leans, trembles and stretches; its pivot is at the feet.")]
        [SerializeField] private Transform _pose;
        [SerializeField] private SpriteRenderer _picture;
        [SerializeField] private SpriteRenderer _halo;
        [SerializeField] private Light2D _glow;
        [SerializeField] private DottedLine _tail;
        [SerializeField] private ParticleSystem _embers;

        [Header("Frames, drawn facing right")]
        [SerializeField] private Sprite[] _run;
        [SerializeField] private Sprite[] _calm;
        [SerializeField] private Sprite _blink;
        [SerializeField] private Sprite[] _nervous;
        [SerializeField] private Sprite[] _scared;
        [SerializeField] private Sprite _cornered;
        [SerializeField] private Sprite _yawn;

        [Header("Feel (looks only, never changes the rules)")]
        [SerializeField, Min(0)] private float _leanDistance = 0.12f;
        [Tooltip("The dotted tail starts this far from its middle, clear of the flame.")]
        [SerializeField, Min(0)] private float _tailGap = 0.55f;
        [SerializeField, Min(0)] private float _trembleSize = 0.035f;
        [SerializeField, Min(0)] private float _trembleSpeed = 55f;
        [SerializeField, Min(0)] private float _runFramesPerSecond = 18f;
        [SerializeField, Min(0)] private float _hopHeight = 0.16f;
        [SerializeField, Min(0)] private float _runLeanDegrees = 10f;
        [SerializeField] private Springy _spring = new Springy(300f, 11f);
        [SerializeField, Min(0.01f)] private float _corneredSeconds = 0.4f;
        [SerializeField, Min(0.01f)] private float _yawnSeconds = 2.5f;
        [SerializeField, Range(0, 0.8f)] private float _yawnStretch = 0.25f;

        [Header("How brightly it burns")]
        [SerializeField, Min(0)] private float _calmGlow = 1.1f;
        [SerializeField, Min(0)] private float _scaredGlow = 1.9f;
        [SerializeField, Range(0, 1)] private float _flicker = 0.12f;
        [SerializeField, Min(0)] private float _calmEmbers = 5f;
        [SerializeField, Min(0)] private float _scaredEmbers = 14f;
        [SerializeField, Min(0)] private float _boltEmbers = 60f;
        [SerializeField, Min(0)] private int _scareSparks = 16;

        private LightMood _shown;
        private float _corneredLeft;
        private float _yawned;
        private float _brightness;
        private float _haloAlpha;

        /// <summary>Current brightness, for the glow on the water.</summary>
        public float Brightness => _brightness;

        private void Awake()
        {
            _haloAlpha = _halo.color.a;
            _runner.NightStarted += OnNightStarted;
        }

        private void OnDestroy() => _runner.NightStarted -= OnNightStarted;

        private void OnNightStarted(NightSim sim)
        {
            _shown = LightMood.Calm;
            _corneredLeft = 0f;
            _yawned = 0f;
            _brightness = _calmGlow;
            _spring.Rest();
            sim.Scared += (plan, gait) =>
            {
                _corneredLeft = plan.Cornered ? _corneredSeconds : 0f;
                _spring.Kick(plan.Cornered ? -7f : 6f);
                _embers.Emit(_scareSparks);
            };
        }

        private void LateUpdate()
        {
            var sim = _runner.Sim;
            var light = sim.Light;
            Vector3 position = Vector2.Lerp(light.PreviousPosition, light.Position, _runner.Blend);
            transform.position = position;

            var toKeeper = sim.Keeper.Position - light.Position;
            var distance = toKeeper.magnitude;
            var toKeeperDirection = distance > 0.001f ? toKeeper / distance : -light.Direction;
            var won = sim.Outcome == NightOutcome.Won;
            var bolting = !won && light.Mood == LightMood.Bolting;
            var wary = !won && light.Mood == LightMood.Wary;
            var worried = !won && !bolting && distance <= _runner.Data.light.runScareRadius;
            var trembling = wary || (worried && distance <= _runner.Data.light.creepScareRadius);

            if (_shown == LightMood.Bolting && light.Mood != LightMood.Bolting) _spring.Kick(-5f);
            _shown = light.Mood;

            ShowTail(sim, position, worried);
            Face(light.Mood == LightMood.Calm ? toKeeperDirection.x : light.Direction.x);

            var offset = worried ? -toKeeperDirection * _leanDistance : Vector2.zero;
            if (trembling) offset.x += Mathf.Sin(Time.time * _trembleSpeed) * _trembleSize;
            if (bolting) offset.y += Mathf.Abs(Mathf.Sin(Time.time * _runFramesPerSecond / 3f * Mathf.PI)) * _hopHeight;
            var stretch = _spring.Step(Time.deltaTime) + Mathf.Sin(Time.time * 7f) * 0.02f;

            _corneredLeft -= Time.deltaTime;
            if (won)
            {
                _yawned = Mathf.MoveTowards(_yawned, 1f, Time.deltaTime / _yawnSeconds);
                stretch += Mathf.Sin(_yawned * Mathf.PI) * _yawnStretch;
                _picture.sprite = _yawned < 0.85f ? _yawn : _blink;
            }
            else if (bolting) _picture.sprite = Loop(_run, _runFramesPerSecond);
            else if (_corneredLeft > 0f) _picture.sprite = _cornered;
            else if (trembling) _picture.sprite = Loop(_scared, 14f);
            else if (worried) _picture.sprite = Loop(_nervous, 10f);
            else _picture.sprite = Time.time % 3.7f < 0.14f ? _blink : Loop(_calm, 8f);

            _pose.localPosition = offset;
            _pose.localRotation = Quaternion.Euler(0f, 0f, bolting ? (_picture.flipX ? 1f : -1f) * _runLeanDegrees : 0f);
            _pose.localScale = Springy.Scale(stretch);
            Burn(bolting, wary);
        }

        private void ShowTail(NightSim sim, Vector2 from, bool worried)
        {
            if (worried)
            {
                var plan = sim.Light.Plan(sim.Keeper, sim.Keeper.Gait == Gait.Creep ? Gait.Creep : Gait.Run);
                if (plan.Distance > 0f)
                {
                    _tail.Show(from + plan.Direction * _tailGap, sim.Light.Position + plan.Direction * plan.Distance);
                    return;
                }
            }
            _tail.Hide();
        }

        private void Face(float x)
        {
            if (Mathf.Abs(x) > 0.12f) _picture.flipX = x < 0f;
        }

        private void Burn(bool bolting, bool wary)
        {
            var target = bolting || wary ? _scaredGlow : _calmGlow;
            _brightness = Mathf.MoveTowards(_brightness, target, Time.deltaTime * 8f);
            var flicker = 1f + (Mathf.PerlinNoise(Time.time * 6f, 0.5f) - 0.5f) * 2f * _flicker;
            _glow.intensity = _brightness * flicker;
            var color = _halo.color;
            color.a = _haloAlpha * _brightness / Mathf.Max(_scaredGlow, 0.01f) * flicker;
            _halo.color = color;
            var emission = _embers.emission;
            emission.rateOverTime = bolting ? _boltEmbers : wary ? _scaredEmbers : _calmEmbers;
        }

        private static Sprite Loop(Sprite[] frames, float framesPerSecond) =>
            frames[Mathf.FloorToInt(Time.time * framesPerSecond) % frames.Length];
    }
}
