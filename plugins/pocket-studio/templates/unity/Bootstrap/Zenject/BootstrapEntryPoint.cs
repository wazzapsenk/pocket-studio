using UnityEngine.SceneManagement;
using Zenject;

namespace Game.Core
{
    /// <summary>Runs when the Bootstrap scene starts and loads MainMenu additively.</summary>
    public sealed class BootstrapEntryPoint : IInitializable
    {
        public const string MainMenuScene = "MainMenu";

        public void Initialize()
        {
            if (SceneManager.GetSceneByName(MainMenuScene).isLoaded) return; // already open in the Editor
            var load = SceneManager.LoadSceneAsync(MainMenuScene, LoadSceneMode.Additive);
            load.completed += _ => SceneManager.SetActiveScene(SceneManager.GetSceneByName(MainMenuScene));
        }
    }
}
