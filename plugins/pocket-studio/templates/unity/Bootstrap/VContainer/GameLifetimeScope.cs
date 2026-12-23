using VContainer;
using VContainer.Unity;

namespace Game.Core
{
    /// <summary>
    /// Composition root in the persistent Bootstrap scene. Register game-wide services here; scene scopes become its children.
    /// </summary>
    public sealed class GameLifetimeScope : LifetimeScope
    {
        protected override void Configure(IContainerBuilder builder) =>
            builder.RegisterEntryPoint<BootstrapEntryPoint>();
    }
}
