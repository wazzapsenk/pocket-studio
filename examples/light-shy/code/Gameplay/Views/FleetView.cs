using System.Collections.Generic;
using UnityEngine;

namespace Game.Gameplay
{
    /// <summary>Puts a ShipView on screen for every ship that appears.</summary>
    public sealed class FleetView : MonoBehaviour
    {
        [SerializeField] private NightRunner _runner;
        [SerializeField] private ShipView _shipPrefab;
        [SerializeField] private GameText _text;

        private readonly List<ShipView> _ships = new List<ShipView>();

        /// <summary>Ships on screen. May hold destroyed ones; check before use.</summary>
        public IReadOnlyList<ShipView> Ships => _ships;

        private void Awake() => _runner.NightStarted += OnNightStarted;
        private void OnDestroy() => _runner.NightStarted -= OnNightStarted;

        private void OnNightStarted(NightSim sim)
        {
            foreach (Transform ship in transform) Destroy(ship.gameObject);
            _ships.Clear();
            sim.ShipAppeared += ship =>
            {
                _ships.RemoveAll(old => old == null);
                var view = Instantiate(_shipPrefab, transform);
                view.Bind(_runner, ship, _text.cheer);
                _ships.Add(view);
            };
        }
    }
}
