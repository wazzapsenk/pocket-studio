using TMPro;
using UnityEngine;

namespace Game.Gameplay
{
    /// <summary>The cow chews. Shine at it and it says so.</summary>
    public sealed class CowView : MonoBehaviour
    {
        [SerializeField] private NightRunner _runner;
        [SerializeField] private TMP_Text _speech;
        [SerializeField] private GameText _text;
        [SerializeField] private Transform _body;
        [SerializeField] private SpriteRenderer _picture;
        [SerializeField] private Sprite _chewing;
        [SerializeField] private Sprite _mooing;
        [SerializeField, Min(0)] private float _speechSeconds = 1.5f;
        [SerializeField] private Springy _spring = new Springy(240f, 10f);

        [SerializeField] private ElbowRoom _elbowRoom = new ElbowRoom(1.5f, 4f);

        private float _speechLeft;

        private void Awake() => _runner.NightStarted += OnNightStarted;
        private void OnDestroy() => _runner.NightStarted -= OnNightStarted;

        private void OnNightStarted(NightSim sim)
        {
            _speechLeft = 0f;
            _speech.text = _text.moo;
            sim.CowLit += () =>
            {
                _speechLeft = _speechSeconds;
                _spring.Kick(6f);
            };
        }

        private void Update()
        {
            var place = _runner.Data.island.cowPosition;
            transform.position = place + _elbowRoom.Step(place, _runner.Sim.Light.Position, Time.deltaTime);

            _speechLeft -= Time.deltaTime;
            var mooing = _speechLeft > 0f;
            _speech.enabled = mooing;
            _picture.sprite = mooing ? _mooing : _chewing;
            var chew = mooing ? 0f : Mathf.Sin(Time.time * 4f) * 0.012f;
            _body.localScale = Springy.Scale(_spring.Step(Time.deltaTime) + chew);
        }
    }
}
