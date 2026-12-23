using Zenject;

namespace Game.Core
{
    /// <summary>
    /// Installer of the SceneContext in the persistent Bootstrap scene. Bind game-wide services here.
    /// </summary>
    public sealed class GameInstaller : MonoInstaller
    {
        public override void InstallBindings() =>
            Container.BindInterfacesTo<BootstrapEntryPoint>().AsSingle();
    }
}
