using UnityEngine;
using UnityEngine.Rendering.Universal;

namespace Game.Gameplay
{
    /// <summary>Fits the island, tower and camera to the layout data, and turns moonlight to dawn when the night is won.</summary>
    public sealed class IslandView : MonoBehaviour
    {
        [SerializeField] private NightRunner _runner;
        [SerializeField] private Camera _camera;
        [SerializeField] private Transform _shore;
        [SerializeField] private Transform _tower;
        [Tooltip("Island size and tower radius the pictures were painted for.")]
        [SerializeField] private Vector2 _paintedSize = new Vector2(14f, 9f);
        [SerializeField, Min(0.1f)] private float _paintedTowerRadius = 0.8f;

        [Header("Moonlight and dawn")]
        [SerializeField] private Light2D _sky;
        [SerializeField] private Color _night = Color.blue;
        [SerializeField] private Color _day = Color.white;
        [SerializeField, Min(0)] private float _nightIntensity = 0.6f;
        [SerializeField, Min(0)] private float _dawnIntensity = 0.9f;
        [SerializeField, Min(0.01f)] private float _dawnSeconds = 2.5f;

        /// <summary>0 at night, 1 when the sun is up.</summary>
        public float Dawn { get; private set; }

        private void Start()
        {
            var island = _runner.Data.island;
            _shore.localScale = new Vector3(island.size.x / _paintedSize.x, island.size.y / _paintedSize.y, 1f);
            _tower.position = island.towerPosition;
            _tower.localScale = Vector3.one * (island.towerRadius / _paintedTowerRadius);
        }

        private void LateUpdate()
        {
            var view = _runner.Data.island.viewSize;
            _camera.orthographicSize = Mathf.Max(view.y, view.x / _camera.aspect) * 0.5f;
            Dawn = _runner.Sim.Outcome == NightOutcome.Won ? Mathf.MoveTowards(Dawn, 1f, Time.deltaTime / _dawnSeconds) : 0f;
            _sky.color = Color.Lerp(_night, _day, Dawn);
            _sky.intensity = Mathf.Lerp(_nightIntensity, _dawnIntensity, Dawn);
        }
    }
}
