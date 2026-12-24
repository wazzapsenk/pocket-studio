using UnityEngine;
using UnityEngine.Rendering.Universal;

namespace Game.Gameplay
{
    /// <summary>
    /// The beam: a wedge of light in the air, and a real 2D light that lights what it touches. Both take their shape
    /// from BeamTuning, so what you see is what lights a rock.
    /// </summary>
    [RequireComponent(typeof(MeshFilter), typeof(MeshRenderer))]
    public sealed class BeamView : MonoBehaviour
    {
        private const int Segments = 24;
        private static readonly int LengthId = Shader.PropertyToID("_BeamLength");
        private static readonly int HalfAngleId = Shader.PropertyToID("_BeamHalfAngle");
        private static readonly int FadeId = Shader.PropertyToID("_BeamFade");

        [SerializeField] private NightRunner _runner;
        [Tooltip("Point light with a cone, pointing along its own up axis.")]
        [SerializeField] private Light2D _light;
        [SerializeField, Min(0)] private float _intensity = 1.6f;
        [SerializeField, Min(0.01f)] private float _fadeSeconds = 0.12f;

        private readonly Vector3[] _vertices = new Vector3[Segments + 2];
        private Mesh _mesh;
        private MeshRenderer _renderer;
        private float _length;
        private float _halfAngle;
        private float _fade;

        private void Awake()
        {
            _renderer = GetComponent<MeshRenderer>();
            _mesh = new Mesh { name = "Beam" };
            var triangles = new int[Segments * 3];
            for (var i = 0; i < Segments; i++)
            {
                triangles[i * 3] = 0;
                triangles[i * 3 + 1] = i + 2;
                triangles[i * 3 + 2] = i + 1;
            }
            _mesh.vertices = _vertices;
            _mesh.triangles = triangles;
            GetComponent<MeshFilter>().sharedMesh = _mesh;
        }

        private void OnDestroy() => Destroy(_mesh);

        private void LateUpdate()
        {
            var light = _runner.Sim.Light;
            // It lights up softly but goes out at once: an off beam must never look on.
            _fade = light.BeamOn ? Mathf.MoveTowards(_fade, 1f, Time.deltaTime / _fadeSeconds) : 0f;
            _renderer.enabled = _light.enabled = light.BeamOn;
            if (!light.BeamOn) return;

            var beam = _runner.Data.beam;
            if (_length != beam.length || _halfAngle != beam.halfAngle) Reshape(beam.length, beam.halfAngle);
            transform.position = Vector2.Lerp(light.PreviousPosition, light.Position, _runner.Blend);
            transform.rotation = Quaternion.Euler(0f, 0f, Mathf.Atan2(light.Direction.y, light.Direction.x) * Mathf.Rad2Deg);
            _light.intensity = _intensity * _fade;
            Shader.SetGlobalFloat(FadeId, _fade);
        }

        private void Reshape(float length, float halfAngle)
        {
            _length = length;
            _halfAngle = halfAngle;
            for (var i = 0; i <= Segments; i++)
            {
                var angle = Mathf.Lerp(-halfAngle, halfAngle, i / (float)Segments) * Mathf.Deg2Rad;
                _vertices[i + 1] = new Vector3(Mathf.Cos(angle), Mathf.Sin(angle)) * length;
            }
            _mesh.vertices = _vertices;
            _mesh.RecalculateBounds();
            _light.pointLightOuterRadius = length;
            _light.pointLightOuterAngle = halfAngle * 2f;
            _light.pointLightInnerAngle = halfAngle * 1.8f;
            Shader.SetGlobalFloat(LengthId, length);
            Shader.SetGlobalFloat(HalfAngleId, halfAngle * Mathf.Deg2Rad);
        }
    }
}
