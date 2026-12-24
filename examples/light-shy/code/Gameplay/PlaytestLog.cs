using System;
using System.Globalization;
using System.IO;
using UnityEngine;

namespace Game.Gameplay
{
    /// <summary>Writes one small CSV per run: scares, ships and wreck causes, for reading after a playtest.</summary>
    public sealed class PlaytestLog : MonoBehaviour
    {
        [SerializeField] private NightRunner _runner;

        private StreamWriter _writer;
        private NightSim _sim;
        private bool[] _rockLit;

        public string FilePath { get; private set; }

        private void Awake()
        {
            var folder = Path.Combine(Application.persistentDataPath, "PlaytestLogs");
            FilePath = Path.Combine(folder, $"{DateTime.Now:yyyy-MM-dd_HH-mm-ss}.csv");
            _rockLit = new bool[_runner.Data.island.routes.Count];
            try
            {
                Directory.CreateDirectory(folder);
                _writer = new StreamWriter(FilePath) { AutoFlush = true };
                _writer.WriteLine("seconds,event,detail");
            }
            catch (Exception exception) when (exception is IOException || exception is UnauthorizedAccessException)
            {
                Debug.LogWarning($"No playtest log this time: {exception.Message}");
            }
            _runner.NightStarted += OnNightStarted;
        }

        private void OnDestroy()
        {
            _runner.NightStarted -= OnNightStarted;
            _writer?.Dispose();
            _writer = null;
        }

        private void OnNightStarted(NightSim sim)
        {
            _sim = sim;
            Array.Clear(_rockLit, 0, _rockLit.Length);
            Write("start", sim.Practice ? "practice" : _runner.Data.night.name);
            sim.Scared += (plan, gait) => Write("scare",
                $"{gait}{(plan.Cornered ? " cornered" : plan.SlipsPast ? " slips past" : "")} {plan.Distance.ToString("0.00", CultureInfo.InvariantCulture)}");
            sim.ShipAppeared += ship => Write("ship", Describe(ship));
            sim.ShipRescued += ship => Write("saved", Describe(ship));
            sim.ShipWrecked += ship => Write("wreck", $"{Describe(ship)} {ship.Cause}");
            sim.Ended += outcome => Write("end", $"{outcome} home {sim.ShipsHome} wrecks {sim.Wrecks}");
        }

        private void FixedUpdate()
        {
            if (_sim == null) return;
            var routes = _runner.Data.island.routes;
            for (var i = 0; i < _rockLit.Length; i++)
            {
                var lit = _sim.Light.Lights(routes[i].rock);
                if (lit && !_rockLit[i]) Write("rock lit", routes[i].label);
                _rockLit[i] = lit;
            }
        }

        private static string Describe(ShipSim ship) => $"{ship.Number} {ship.Route.label}";

        private void Write(string what, string detail) =>
            _writer?.WriteLine($"{_sim.Time.ToString("0.00", CultureInfo.InvariantCulture)},{what},{detail}");
    }
}
