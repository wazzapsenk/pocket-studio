using System.Collections.Generic;
using UnityEngine;

namespace Game.Gameplay
{
    /// <summary>A row of dots between two points.</summary>
    public sealed class DottedLine : MonoBehaviour
    {
        [SerializeField] private SpriteRenderer _dotPrefab;
        [SerializeField, Min(0.05f)] private float _spacing = 0.4f;

        private readonly List<SpriteRenderer> _dots = new List<SpriteRenderer>();

        public void Show(Vector2 from, Vector2 to)
        {
            var length = Vector2.Distance(from, to);
            var count = Mathf.FloorToInt(length / _spacing);
            while (_dots.Count < count) _dots.Add(Instantiate(_dotPrefab, transform));
            var direction = (to - from).normalized;
            for (var i = 0; i < _dots.Count; i++)
            {
                var used = i < count;
                _dots[i].enabled = used;
                // Counted back from the end, so the last dot marks exactly where the line stops.
                if (used) _dots[i].transform.position = to - direction * (i * _spacing);
            }
        }

        public void Hide()
        {
            for (var i = 0; i < _dots.Count; i++) _dots[i].enabled = false;
        }
    }
}
