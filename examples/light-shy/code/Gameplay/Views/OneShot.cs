using UnityEngine;

namespace Game.Gameplay
{
    /// <summary>Plays a few painted frames once and removes itself.</summary>
    public sealed class OneShot : MonoBehaviour
    {
        [SerializeField] private SpriteRenderer _picture;
        [SerializeField] private Sprite[] _frames;
        [SerializeField, Min(0.01f)] private float _frameSeconds = 0.12f;
        [SerializeField] private float _growPerSecond = 0.4f;
        [Tooltip("Total life; longer than the frames when particles need time to land.")]
        [SerializeField, Min(0.1f)] private float _lifeSeconds = 1.5f;

        private float _age;

        private void Update()
        {
            _age += Time.deltaTime;
            var frame = Mathf.FloorToInt(_age / _frameSeconds);
            _picture.enabled = frame < _frames.Length;
            if (_picture.enabled)
            {
                _picture.sprite = _frames[frame];
                var color = _picture.color;
                color.a = Mathf.Clamp01((_frames.Length * _frameSeconds - _age) / _frameSeconds);
                _picture.color = color;
            }
            _picture.transform.localScale += Vector3.one * (_growPerSecond * Time.deltaTime);
            if (_age > _lifeSeconds) Destroy(gameObject);
        }
    }
}
