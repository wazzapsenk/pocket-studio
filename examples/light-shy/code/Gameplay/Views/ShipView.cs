using TMPro;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

namespace Game.Gameplay
{
    /// <summary>One ship: rocking hull with a lantern, ring, dotted route, a happy hop when saved, a splash and a rowing crew when not.</summary>
    public sealed class ShipView : MonoBehaviour
    {
        [Tooltip("Rocks and hops; its pivot is at the waterline.")]
        [SerializeField] private Transform _hull;
        [SerializeField] private SpriteRenderer _picture;
        [Tooltip("Foam that washes over the front of the hull.")]
        [SerializeField] private SpriteRenderer _wake;
        [SerializeField] private SpriteRenderer _reflection;
        [SerializeField] private Light2D _lantern;
        [SerializeField] private SpriteRenderer _lanternHalo;
        [SerializeField] private RingView _ring;
        [SerializeField] private DottedLine _routeLine;
        [SerializeField] private SpriteRenderer _crew;
        [SerializeField] private TMP_Text _speech;
        [SerializeField] private ParticleSystem _joy;
        [SerializeField] private GameObject _splashPrefab;

        [Header("Pictures, drawn facing right")]
        [SerializeField] private Sprite _sailing;
        [SerializeField] private Sprite _happy;
        [SerializeField] private Sprite _wrecked;

        [Header("Feel (looks only)")]
        [SerializeField, Min(0)] private float _rockDegrees = 4f;
        [SerializeField, Min(0)] private float _rockSpeed = 1.7f;
        [SerializeField, Min(0)] private float _bobHeight = 0.06f;
        [SerializeField, Min(0)] private float _hopHeight = 0.7f;
        [SerializeField, Min(0.05f)] private float _hopSeconds = 0.5f;
        [SerializeField, Min(0)] private int _hops = 2;
        [Tooltip("How far a wrecked ship lurches onto the rock.")]
        [SerializeField, Min(0)] private float _lurch = 0.35f;
        [SerializeField, Min(0)] private float _sinkDepth = 0.35f;
        [SerializeField] private float _wreckTilt = 13f;
        [Tooltip("Ships tie up this far out from the jetty point, on the water, and ease into it from this distance.")]
        [SerializeField, Min(0)] private float _dockGap = 1.55f;
        [SerializeField, Min(0.1f)] private float _dockApproach = 3.4f;
        [Tooltip("After this many seconds at the jetty the ship sails off into the dark.")]
        [SerializeField, Min(0)] private float _moorSeconds = 3f;
        [SerializeField, Min(0)] private float _leaveSpeed = 0.9f;
        [SerializeField] private Springy _spring = new Springy(220f, 10f);
        [SerializeField, Min(0)] private float _crewSpeed = 1.2f;
        [Tooltip("The crew rows out once the spray has come down.")]
        [SerializeField, Min(0)] private float _crewDelay = 0.9f;
        [SerializeField, Min(0)] private float _crewGap = 1.35f;
        [SerializeField, Min(0)] private float _cheerSeconds = 2f;
        [Tooltip("Seconds a docked or wrecked ship stays on screen.")]
        [SerializeField, Min(0)] private float _lingerSeconds = 6f;
        [SerializeField, Min(0.1f)] private float _fadeSeconds = 1f;
        [Tooltip("The ring and the cheer stay at least this far inside the screen (sideways, up and down).")]
        [SerializeField] private Vector2 _screenMargin = new Vector2(1.6f, 0.6f);

        private NightRunner _runner;
        private ShipSim _ship;
        private ShipState _shown;
        private float _stateSeconds;
        private Vector2 _ringOffset;
        private Vector2 _speechOffset;
        private Vector3 _lanternPlace;
        private Vector3 _wakePlace;
        private float _wakeAlpha;
        private float _reflectionAlpha;

        public Vector2 LanternPosition => _lantern.transform.position;
        public bool LanternOn => _lantern.enabled;

        public void Bind(NightRunner runner, ShipSim ship, string cheer)
        {
            _runner = runner;
            _ship = ship;
            _ringOffset = _ring.transform.localPosition;
            _speechOffset = _speech.transform.localPosition;
            _lanternPlace = _lantern.transform.localPosition;
            _wakePlace = _wake.transform.localPosition;
            _wakeAlpha = _wake.color.a;
            _reflectionAlpha = _reflection.color.a;
            _speech.text = cheer;
            _speech.enabled = false;
            _crew.gameObject.SetActive(false);
            _picture.sprite = _sailing;
            LateUpdate();
        }

        private Vector2 Outward => (_ship.Route.start - _ship.Route.jetty).normalized;
        private bool Leaving => _shown == ShipState.Docked && _stateSeconds > _moorSeconds;

        private void LateUpdate()
        {
            if (_ship.State != _shown) Enter(_ship.State);
            _stateSeconds += Time.deltaTime;

            transform.position = PlaceOnWater();
            KeepOnScreen(_ring.transform, _ringOffset);
            KeepOnScreen(_speech.transform, _speechOffset);

            if (_shown == ShipState.Wrecked) ShowWreck();
            else ShowSailing();

            if (_shown == ShipState.Incoming)
            {
                _ring.SetFill(_ship.LitSeconds / _runner.Data.beam.litSecondsNeeded);
                _routeLine.Show(transform.position, _ship.Route.rock);
            }

            if (_speech.enabled && _stateSeconds > _cheerSeconds) _speech.enabled = false;
            if (!_ship.Finished) return;
            var alpha = Mathf.Clamp01((_lingerSeconds - _stateSeconds) / _fadeSeconds);
            SetAlpha(_picture, alpha);
            SetAlpha(_crew, alpha);
            SetAlpha(_wake, alpha * _wakeAlpha);
            SetAlpha(_reflection, alpha * _reflectionAlpha);
            if (alpha < 0.6f) _lantern.enabled = _lanternHalo.enabled = false;
            if (_stateSeconds > _lingerSeconds) Destroy(gameObject);
        }

        // The rules end a trip on the shore. On screen the ship ties up at the outer end of the jetty, then sails off.
        private Vector2 PlaceOnWater()
        {
            var place = Vector2.Lerp(_ship.PreviousPosition, _ship.Position, _runner.Blend);
            if (_shown != ShipState.Rescued && _shown != ShipState.Docked) return place;
            var near = 1f - Vector2.Distance(place, _ship.Route.jetty) / _dockApproach;
            place += Outward * (_dockGap * Mathf.SmoothStep(0f, 1f, near));
            if (!Leaving) return place;
            var time = _stateSeconds - _moorSeconds;
            return place + LeaveDirection() * (_leaveSpeed * time * Mathf.Min(1f, time * 0.5f));
        }

        // Clear of the rock and the island: side jetties leave downward, the others straight out.
        private Vector2 LeaveDirection()
        {
            var jetty = _ship.Route.jetty;
            var direction = Mathf.Abs(jetty.y) > 1f ? new Vector2(-0.25f, 1f) * Mathf.Sign(jetty.y) : new Vector2(Outward.x * 0.6f, -0.8f);
            return direction.normalized;
        }

        private void ShowSailing()
        {
            var left = Leaving ? LeaveDirection().x < 0f : _ship.Heading.x < 0f;
            _picture.flipX = left;
            _wake.flipX = left;
            _lantern.transform.localPosition = Mirror(_lanternPlace, left);
            _wake.transform.localPosition = Mirror(_wakePlace, left);

            var time = Time.time * _rockSpeed + _ship.Number;
            var hop = 0f;
            if (_shown == ShipState.Rescued && _stateSeconds < _hopSeconds * _hops)
            {
                var beat = _stateSeconds / _hopSeconds;
                hop = Mathf.Abs(Mathf.Sin(beat * Mathf.PI)) * _hopHeight / (1f + Mathf.Floor(beat));
            }
            _hull.localPosition = new Vector3(0f, Mathf.Sin(time * 1.3f) * _bobHeight + hop);
            _hull.localRotation = Quaternion.Euler(0f, 0f, Mathf.Sin(time) * _rockDegrees);
            _hull.localScale = Springy.Scale(_spring.Step(Time.deltaTime));
            _wake.transform.localScale = new Vector3(1f + Mathf.Sin(time * 2.1f) * 0.06f, 1f + Mathf.Sin(time * 2.9f) * 0.1f, 1f);
        }

        private void ShowWreck()
        {
            var onto = Mathf.Clamp01(_stateSeconds / 0.12f) * _lurch;
            var sink = Mathf.SmoothStep(0f, 1f, _stateSeconds / _lingerSeconds) * _sinkDepth;
            var tilt = -Mathf.Sign(_ship.Heading.x) * _wreckTilt;
            _hull.localPosition = (Vector3)(_ship.Heading * onto) + Vector3.down * sink;
            _hull.localRotation = Quaternion.Euler(0f, 0f, tilt * Mathf.Clamp01(_stateSeconds / 0.2f) + Mathf.Sin(Time.time * _rockSpeed) * _rockDegrees * 0.4f);
            _hull.localScale = Springy.Scale(_spring.Step(Time.deltaTime));
            _wake.transform.localPosition = _wakePlace + (Vector3)(_ship.Heading * onto);
            _wake.transform.localScale = new Vector3(1.15f, 1.25f + Mathf.Sin(Time.time * 3f) * 0.08f, 1f);

            var rowing = _stateSeconds > _crewDelay;
            _crew.gameObject.SetActive(rowing);
            if (!rowing) return;
            var landing = _ship.Route.jetty + Outward * _crewGap;
            _crew.transform.position = Vector2.MoveTowards(_crew.transform.position, landing, _crewSpeed * Time.deltaTime);
            _crew.transform.localRotation = Quaternion.Euler(0f, 0f, Mathf.Sin(Time.time * 5f) * 4f);
        }

        // Above the ship; when the screen ends there, beside it, toward the middle.
        private void KeepOnScreen(Transform label, Vector2 offset)
        {
            var edge = _runner.Data.island.viewSize * 0.5f - _screenMargin;
            var target = (Vector2)transform.position + offset;
            if (target.y > edge.y) target.x -= Mathf.Sign(target.x) * 1.9f;
            label.position = new Vector2(Mathf.Clamp(target.x, -edge.x, edge.x), Mathf.Clamp(target.y, -edge.y, edge.y));
        }

        private void Enter(ShipState state)
        {
            _shown = state;
            _stateSeconds = 0f;
            _routeLine.Hide();
            _ring.gameObject.SetActive(state == ShipState.Incoming);
            switch (state)
            {
                case ShipState.Rescued:
                    _speech.enabled = true;
                    _picture.sprite = _happy;
                    _spring.Kick(5f);
                    _joy.Play();
                    break;
                case ShipState.Docked:
                    _spring.Kick(-3f);
                    break;
                case ShipState.Wrecked:
                    _picture.sprite = _wrecked;
                    GetComponent<SortingGroup>().sortingOrder = 1; // on the rock, not behind it
                    _lantern.enabled = _lanternHalo.enabled = false;
                    _spring.Kick(-7f);
                    _crew.flipX = _ship.Heading.x < 0f;
                    _crew.transform.position = _ship.Route.rock - Outward * 1.3f + Vector2.down * 0.4f;
                    Instantiate(_splashPrefab, Vector2.Lerp(_ship.Position, _ship.Route.rock, 0.55f) + Vector2.down * 0.5f, Quaternion.identity);
                    break;
            }
        }

        private static Vector3 Mirror(Vector3 place, bool mirrored) => new Vector3(mirrored ? -place.x : place.x, place.y, place.z);

        private static void SetAlpha(SpriteRenderer picture, float alpha)
        {
            var color = picture.color;
            color.a = alpha;
            picture.color = color;
        }
    }
}
