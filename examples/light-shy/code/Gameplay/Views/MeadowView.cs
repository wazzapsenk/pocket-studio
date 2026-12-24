using UnityEngine;

namespace Game.Gameplay
{
    /// <summary>Sways its children in the wind and brushes them aside when somebody runs past.</summary>
    public sealed class MeadowView : MonoBehaviour
    {
        [SerializeField] private Transform _keeper;
        [SerializeField] private Transform _light;
        [SerializeField, Min(0)] private float _swayDegrees = 5f;
        [SerializeField, Min(0)] private float _swaySpeed = 1.6f;
        [SerializeField, Min(0)] private float _brushDegrees = 28f;
        [SerializeField, Min(0.1f)] private float _brushRadius = 0.8f;

        private Transform[] _plants;
        private float[] _bends;

        private void Awake()
        {
            _plants = new Transform[transform.childCount];
            _bends = new float[_plants.Length];
            for (var i = 0; i < _plants.Length; i++) _plants[i] = transform.GetChild(i);
        }

        private void Update()
        {
            for (var i = 0; i < _plants.Length; i++)
            {
                Vector2 place = _plants[i].position;
                var gust = Mathf.Sin(Time.time * _swaySpeed - place.x * 0.6f + place.y * 0.25f);
                var push = Brush(place, _keeper.position) + Brush(place, _light.position);
                _bends[i] = Mathf.Lerp(_bends[i], push * _brushDegrees, 1f - Mathf.Exp(-12f * Time.deltaTime));
                _plants[i].localRotation = Quaternion.Euler(0f, 0f, gust * _swayDegrees + _bends[i]);
            }
        }

        // Away from whoever passes; positive turns to the left.
        private float Brush(Vector2 plant, Vector2 passer)
        {
            var offset = plant - passer;
            var near = 1f - offset.magnitude / _brushRadius;
            return near <= 0f ? 0f : near * (offset.x > 0f ? -1f : 1f);
        }
    }
}
