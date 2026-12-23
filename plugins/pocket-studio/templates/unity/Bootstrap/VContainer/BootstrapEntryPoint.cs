using UnityEngine.SceneManagement;
using VContainer.Unity;

namespace Game.Core
{
    /// <summary>Runs when the Bootstrap scene starts and loads MainMenu additively.</summary>
    public sealed class BootstrapEntryPoint : IStartable
    {
        public const string MainMenuScene = "MainMenu";

        public void Start()
        {
            if (SceneManager.GetSceneByName(MainMenuScene).isLoaded) return; // already open in the Editor
            var load = SceneManager.LoadSceneAsync(MainMenuScene, LoadSceneMode.Additive);
            load.completed += _ => SceneManager.SetActiveScene(SceneManager.GetSceneByName(MainMenuScene));
        }
    }
}
