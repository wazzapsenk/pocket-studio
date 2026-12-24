using UnityEngine;
using UnityEngine.Rendering.Universal;

namespace Game.Gameplay
{
    /// <summary>Candle flicker for windows and lanterns.</summary>
    [RequireComponent(typeof(Light2D))]
    public sealed class Flicker : MonoBehaviour
    {
        [SerializeField, Range(0, 1)] private float _amount = 0.15f;
        [SerializeField, Min(0)] private float _speed = 4f;

        private Light2D _light;
        private float _intensity;
        private float _seed;

        private void Awake()
        {
            _light = GetComponent<Light2D>();
            _intensity = _light.intensity;
            _seed = transform.position.x * 7.3f + transform.position.y * 3.1f;
        }

        private void Update() =>
            _light.intensity = _intensity * (1f + (Mathf.PerlinNoise(Time.time * _speed, _seed) - 0.5f) * 2f * _amount);
    }
}
