using System.Collections.Generic;
using UnityEngine;

namespace Game.Gameplay
{
    [CreateAssetMenu(menuName = "Light Shy/Island Layout")]
    public sealed class IslandLayout : ScriptableObject
    {
        [Tooltip("Width and height of the oval island, centred on (0, 0).")]
        public Vector2 size = new Vector2(14f, 9f);
        public Vector2 towerPosition = new Vector2(0f, 3.2f);
        [Min(0)] public float towerRadius = 0.8f;
        public Vector2 keeperStart = new Vector2(-3f, 0f);
        public Vector2 lightStart = Vector2.zero;
        [Tooltip("World units that must always be visible.")]
        public Vector2 viewSize = new Vector2(32f, 18f);

        [Header("Cow")]
        public Vector2 cowPosition = new Vector2(-3f, -2f);
        [Min(0)] public float cowCooldown = 5f;

        [Tooltip("Every route on this island. Each one has a rock, also in practice mode.")]
        public List<Route> routes = new List<Route>();
    }
}
