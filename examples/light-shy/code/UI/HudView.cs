using Game.Gameplay;
using TMPro;
using UnityEngine;
using UnityEngine.UI;

namespace Game.UI
{
    /// <summary>Ships to come, wreck marks, the wreck line, and the pause and result panels.</summary>
    public sealed class HudView : MonoBehaviour
    {
        [SerializeField] private NightRunner _runner;
        [SerializeField] private GameText _text;
        [SerializeField] private TMP_Text _shipsToCome;
        [SerializeField] private TMP_Text _controls;
        [SerializeField] private TMP_Text _message;
        [SerializeField] private RectTransform _wreckMarks;
        [SerializeField] private Image _wreckMarkPrefab;
        [SerializeField] private GameObject _pausePanel;
        [SerializeField] private TMP_Text _pauseText;
        [SerializeField] private GameObject _resultPanel;
        [SerializeField] private TMP_Text _resultText;
        [SerializeField] private TMP_Text _resultPrompt;
        [Tooltip("Parchment behind the wreck line; hidden with it.")]
        [SerializeField] private RectTransform _messagePanel;
        [SerializeField] private Sprite _markAfloat;
        [SerializeField] private Sprite _markWrecked;
        [SerializeField, Min(0)] private float _messageSeconds = 5f;

        [Header("Controls: for the device in use, gone after a while, back on pause")]
        [SerializeField] private CanvasGroup _controlsPanel;
        [SerializeField, Min(0)] private float _controlsSeconds = 14f;
        [SerializeField, Min(0.01f)] private float _controlsFadeSeconds = 1.5f;

        [Header("Panels pop in")]
        [SerializeField, Min(0.01f)] private float _popSeconds = 0.35f;
        [SerializeField] private AnimationCurve _pop = AnimationCurve.EaseInOut(0f, 0f, 1f, 1f);

        private Image[] _marks;
        private string[] _controlLines;
        private float _nightAge;
        private float _messageAge;
        private float _resultAge;
        private float _markAge;
        private NightSim _sim;
        private float _messageLeft;

        private void Awake()
        {
            _marks = new Image[_runner.Data.night.wrecksToLose];
            for (var i = 0; i < _marks.Length; i++) _marks[i] = Instantiate(_wreckMarkPrefab, _wreckMarks);
            _controlLines = _text.controls.Split('\n'); // keyboard, then gamepad
            _pauseText.text = _text.paused;
            _resultPrompt.text = _text.restartPrompt;
            _runner.NightStarted += OnNightStarted;
            _runner.PauseChanged += _pausePanel.SetActive;
            _pausePanel.SetActive(_runner.Paused);
        }

        private void OnDestroy()
        {
            _runner.NightStarted -= OnNightStarted;
            _runner.PauseChanged -= _pausePanel.SetActive;
        }

        private void Update()
        {
            _messageAge = Pop(_messagePanel, _messageAge);
            _resultAge = Pop(_resultPanel.transform, _resultAge);
            if (_sim != null && _sim.Wrecks > 0) _markAge = Pop(_marks[_sim.Wrecks - 1].transform, _markAge);

            _nightAge += Time.deltaTime;
            var ended = _sim != null && _sim.Outcome != NightOutcome.Playing;
            var shown = _runner.Paused ? 1f : Mathf.Clamp01((_controlsSeconds - _nightAge) / _controlsFadeSeconds);
            _controlsPanel.alpha = ended ? 0f : shown;
            _controls.text = _controlLines[_runner.UsingGamepad ? _controlLines.Length - 1 : 0];

            // The last cause line stays up next to the result.
            if (_messageLeft <= 0f || _sim.Outcome != NightOutcome.Playing) return;
            _messageLeft -= Time.deltaTime;
            if (_messageLeft <= 0f) _messagePanel.gameObject.SetActive(false);
        }

        private float Pop(Transform panel, float age)
        {
            age = Mathf.Min(age + Time.deltaTime / _popSeconds, 1f);
            panel.localScale = Vector3.one * _pop.Evaluate(age);
            return age;
        }

        private void OnNightStarted(NightSim sim)
        {
            _sim = sim;
            _messageLeft = 0f;
            _nightAge = 0f;
            _messagePanel.gameObject.SetActive(false);
            _resultPanel.SetActive(false);
            foreach (var mark in _marks) mark.transform.localScale = Vector3.one;
            _wreckMarks.gameObject.SetActive(!sim.Practice);
            Refresh();
            sim.ShipAppeared += _ => Refresh();
            sim.ShipWrecked += ship =>
            {
                _message.text = _text.For(ship.Cause);
                _messageLeft = _messageSeconds;
                _messagePanel.gameObject.SetActive(true);
                _messageAge = _markAge = 0f;
                Refresh();
            };
            sim.Ended += outcome =>
            {
                _resultText.text = outcome == NightOutcome.Won
                    ? string.Format(_text.won, sim.ShipsHome, _runner.Data.night.ships.Count)
                    : _text.lost;
                _resultAge = 0f;
                _resultPanel.SetActive(true);
            };
        }

        private void Refresh()
        {
            _shipsToCome.text = _sim.Practice ? _text.practice : string.Format(_text.shipsToCome, _sim.ShipsToCome);
            for (var i = 0; i < _marks.Length; i++) _marks[i].sprite = i < _sim.Wrecks ? _markWrecked : _markAfloat;
        }
    }
}
