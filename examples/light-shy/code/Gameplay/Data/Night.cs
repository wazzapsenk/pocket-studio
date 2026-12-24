using System;
using System.Collections.Generic;
using UnityEngine;

namespace Game.Gameplay
{
    [CreateAssetMenu(menuName = "Light Shy/Night")]
    public sealed class Night : ScriptableObject
    {
        [Serializable]
        public struct Ship
        {
            public Route route;
            [Tooltip("Seconds from appearing to the last safe point.")]
            [Min(0.1f)] public float warningTime;
        }

        public List<Ship> ships = new List<Ship>();
        [Min(1)] public int wrecksToLose = 3;
        [Tooltip("Seconds between one ship docking or wrecking and the next one appearing.")]
        [Min(0)] public float gapSeconds = 3f;
    }
}
