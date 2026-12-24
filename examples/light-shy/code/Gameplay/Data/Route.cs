using UnityEngine;

namespace Game.Gameplay
{
    [CreateAssetMenu(menuName = "Light Shy/Route")]
    public sealed class Route : ScriptableObject
    {
        public string label;
        public Vector2 start;
        public Vector2 rock;
        public Vector2 jetty;
    }
}
