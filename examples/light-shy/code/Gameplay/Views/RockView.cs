using UnityEngine;
using UnityEngine.Rendering.Universal;

namespace Game.Gameplay
{
    /// <summary>One route's rock and jetty. The rock glows warm while the beam is on it.</summary>
    public sealed class RockView : MonoBehaviour
    {
        [SerializeField] private NightRunner _runner;
        [SerializeField] private Route _route;
        [SerializeField] private SpriteRenderer _rock;
        [Tooltip("The same rock painted in firelight, faded in over the dark one.")]
        [SerializeField] private SpriteRenderer _golden;
        [SerializeField] private SpriteRenderer _glow;
        [SerializeField] private Light2D _litLight;
        [SerializeField] private Transform _jetty;
        [SerializeField, Min(0.01f)] private float _fadeSeconds = 0.1f;

        [SerializeField] private float _waterLineHeight = 0.22f;

        private float _shine;
        private float _glowAlpha;
        private float _intensity;

        /// <summary>Middle of the rock where it meets the water.</summary>
        public Vector2 WaterLine => (Vector2)_rock.transform.position + Vector2.up * _waterLineHeight;

        private void Awake()
        {
            _glowAlpha = _glow.color.a;
            _intensity = _litLight.intensity;
        }

        private void Start()
        {
            transform.position = _route.rock;
            _jetty.position = _route.jetty;
        }

        private void LateUpdate()
        {
            var lit = _runner.Sim.Light.Lights(_route.rock);
            _shine = Mathf.MoveTowards(_shine, lit ? 1f : 0f, Time.deltaTime / _fadeSeconds);
            _golden.color = new Color(1f, 1f, 1f, _shine);
            _golden.enabled = _litLight.enabled = _glow.enabled = _shine > 0f;
            _litLight.intensity = _intensity * _shine;
            var glow = _glow.color;
            glow.a = _glowAlpha * _shine;
            _glow.color = glow;
        }
    }
}
