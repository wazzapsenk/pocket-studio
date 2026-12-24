using UnityEngine;

namespace Game.Gameplay
{
    /// <summary>Tells the painted sea where the light, beam, rocks and lanterns are, and drifts wave crests over it.</summary>
    public sealed class SeaView : MonoBehaviour
    {
        private const int Slots = 4; // size of the arrays in PaintedSea.shader
        private static readonly int LightId = Shader.PropertyToID("_ShyLight");
        private static readonly int BeamId = Shader.PropertyToID("_ShyBeam");
        private static readonly int IslandId = Shader.PropertyToID("_ShyIsland");
        private static readonly int RocksId = Shader.PropertyToID("_ShyRocks");
        private static readonly int LanternsId = Shader.PropertyToID("_ShyLanterns");
        private static readonly int DawnId = Shader.PropertyToID("_ShyDawn");

        [SerializeField] private NightRunner _runner;
        [SerializeField] private IslandView _island;
        [SerializeField] private FleetView _fleet;
        [SerializeField] private LightView _light;
        [SerializeField] private RockView[] _rocks;
        [SerializeField, Min(0)] private float _rockFoamRadius = 0.62f;
        [SerializeField, Min(0)] private float _glowRadius = 3.6f;
        [SerializeField, Min(0)] private float _glowStrength = 0.45f;
        [SerializeField] private Color _dawnColor = Color.white;
        [Tooltip("The moon's reflection. It shimmers, and goes when the sun comes up.")]
        [SerializeField] private SpriteRenderer _moon;

        [Header("Wave crests")]
        [SerializeField] private SpriteRenderer _crestPrefab;
        [SerializeField] private Sprite[] _crests;
        [SerializeField, Min(0)] private int _crestCount = 26;
        [SerializeField] private Vector2 _crestDrift = new Vector2(-0.18f, -0.3f);
        [SerializeField, Min(0.5f)] private float _crestSeconds = 6f;
        [SerializeField, Range(0, 1)] private float _crestAlpha = 0.55f;
        [Tooltip("Crests keep this far from the island.")]
        [SerializeField, Min(0)] private float _crestClearance = 1.8f;

        private readonly Vector4[] _rockData = new Vector4[Slots];
        private readonly Vector4[] _lanternData = new Vector4[Slots];
        private SpriteRenderer[] _waves;
        private float[] _ages;
        private float[] _sizes;
        private float _fade;
        private float _moonAlpha;

        private void Start()
        {
            _moonAlpha = _moon.color.a;
            _waves = new SpriteRenderer[_crestCount];
            _ages = new float[_crestCount];
            _sizes = new float[_crestCount];
            for (var i = 0; i < _crestCount; i++)
            {
                _waves[i] = Instantiate(_crestPrefab, transform);
                Roll(i);
                _ages[i] = Random.value;
            }
        }

        private void LateUpdate()
        {
            var light = _runner.Sim.Light;
            var beam = _runner.Data.beam;
            Vector2 position = _light.transform.position;
            _fade = light.BeamOn ? 1f : 0f;
            Shader.SetGlobalVector(LightId, new Vector4(position.x, position.y, _glowRadius, _glowStrength * _light.Brightness));
            Shader.SetGlobalVector(BeamId, new Vector4(light.Direction.x, light.Direction.y, beam.length * _fade, Mathf.Cos(beam.halfAngle * Mathf.Deg2Rad)));
            Shader.SetGlobalVector(IslandId, _runner.Data.island.size * 0.5f);
            Shader.SetGlobalVector(DawnId, new Vector4(_dawnColor.r, _dawnColor.g, _dawnColor.b, _island.Dawn));

            for (var i = 0; i < Slots; i++)
            {
                var hasRock = i < _rocks.Length;
                var rock = hasRock ? _rocks[i].WaterLine : Vector2.zero;
                _rockData[i] = new Vector4(rock.x, rock.y, hasRock ? _rockFoamRadius : 0f, 0f);
                _lanternData[i] = Vector4.zero;
            }
            var lantern = 0;
            var ships = _fleet.Ships;
            for (var i = 0; i < ships.Count && lantern < Slots; i++)
            {
                if (ships[i] == null || !ships[i].LanternOn) continue;
                var place = ships[i].LanternPosition;
                _lanternData[lantern++] = new Vector4(place.x, place.y - 0.9f, 1f, 0f);
            }
            Shader.SetGlobalVectorArray(RocksId, _rockData);
            Shader.SetGlobalVectorArray(LanternsId, _lanternData);
            DriftCrests();

            var moon = _moon.color;
            moon.a = _moonAlpha * (1f - _island.Dawn) * (0.9f + 0.1f * Mathf.Sin(Time.time * 1.3f));
            _moon.color = moon;
            _moon.transform.localScale = new Vector3(1f + 0.05f * Mathf.Sin(Time.time * 0.9f), 1f + 0.02f * Mathf.Sin(Time.time * 1.7f), 1f);
        }

        private void DriftCrests()
        {
            for (var i = 0; i < _waves.Length; i++)
            {
                _ages[i] += Time.deltaTime / _crestSeconds;
                if (_ages[i] >= 1f) Roll(i);
                var swell = Mathf.Sin(_ages[i] * Mathf.PI);
                var wave = _waves[i];
                wave.transform.position += (Vector3)(_crestDrift * Time.deltaTime);
                wave.transform.localScale = new Vector3(0.75f + swell * 0.25f, 0.45f + swell * 0.55f, 1f) * _sizes[i];
                var color = wave.color;
                color.a = swell * _crestAlpha;
                wave.color = color;
            }
        }

        private void Roll(int i)
        {
            var view = _runner.Data.island.viewSize * 0.5f;
            var keepOut = _runner.Data.island.size * 0.5f + Vector2.one * _crestClearance;
            Vector2 place;
            var tries = 0;
            do place = new Vector2(Random.Range(-view.x, view.x), Random.Range(-view.y, view.y));
            while (tries++ < 20 && (place / keepOut).sqrMagnitude < 1f);
            _ages[i] = 0f;
            _sizes[i] = Random.Range(0.8f, 1.9f);
            _waves[i].transform.position = place;
            _waves[i].sprite = _crests[Random.Range(0, _crests.Length)];
            _waves[i].flipX = Random.value < 0.5f;
        }
    }
}
