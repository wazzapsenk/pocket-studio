using System;
using UnityEngine;

namespace Game.Gameplay
{
    /// <summary>Runs one night: feeds input to the simulation on the fixed step; handles restart, practice and pause.</summary>
    [DefaultExecutionOrder(-100)]
    public sealed class NightRunner : MonoBehaviour
    {
        [SerializeField] private NightData _data;
        [SerializeField] private PlayerInputReader _input;
        [SerializeField] private bool _startInPractice;

        private KeeperCommand _command;

        public NightData Data => _data;
        public NightSim Sim { get; private set; }
        public bool Paused { get; private set; }
        public bool UsingGamepad => _input.UsingGamepad;
        /// <summary>How far the picture is between the last two simulation steps, 0 to 1.</summary>
        public float Blend => Mathf.Clamp01((Time.time - Time.fixedTime) / Time.fixedDeltaTime);
        /// <summary>Set by tests and tools to play instead of the player.</summary>
        public Func<NightSim, KeeperCommand> CommandSource { get; set; }

        /// <summary>A new night was created. Subscribe to its events here; also raised for the first one, in Start.</summary>
        public event Action<NightSim> NightStarted;
        public event Action<bool> PauseChanged;

        private void Awake() => Sim = new NightSim(_data, _startInPractice);

        private void Start() => NightStarted?.Invoke(Sim);

        private void Update()
        {
            if (_input.PausePressed) SetPaused(!Paused);
            var ended = Sim.Outcome != NightOutcome.Playing;
            if (_input.PracticePressed) Begin(!Sim.Practice);
            else if (_input.RestartPressed || (ended && _input.ConfirmPressed)) Begin(Sim.Practice);
            _command = _input.ReadCommand(_data.keeper);
        }

        private void FixedUpdate() => Sim.Step(Time.fixedDeltaTime, CommandSource?.Invoke(Sim) ?? _command);

        private void OnApplicationFocus(bool hasFocus)
        {
            if (!hasFocus) SetPaused(true);
        }

        private void OnDestroy() => Time.timeScale = 1f;

        /// <summary>Starts the night, or practice, from the beginning.</summary>
        public void Begin(bool practice)
        {
            SetPaused(false);
            Sim = new NightSim(_data, practice);
            NightStarted?.Invoke(Sim);
        }

        public void SetPaused(bool paused)
        {
            if (Paused == paused) return;
            Paused = paused;
            Time.timeScale = paused ? 0f : 1f;
            PauseChanged?.Invoke(paused);
        }
    }
}
