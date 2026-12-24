using System;

namespace Game.Gameplay
{
    /// <summary>All data assets one night needs.</summary>
    [Serializable]
    public sealed class NightData
    {
        public Night night;
        public IslandLayout island;
        public LightTuning light;
        public BeamTuning beam;
        public KeeperTuning keeper;
        public ShipTuning ship;
    }
}
