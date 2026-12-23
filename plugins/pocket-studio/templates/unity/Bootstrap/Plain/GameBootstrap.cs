using UnityEngine;
using UnityEngine.SceneManagement;

namespace Game.Core
{
    /// <summary>
    /// Entry point in the persistent Bootstrap scene. Create game-wide services here, then MainMenu loads additively.
    /// </summary>
    public sealed class GameBootstrap : MonoBehaviour
    {
        public const string MainMenuScene = "MainMenu";

        private void Start()
        {
            if (SceneManager.GetSceneByName(MainMenuScene).isLoaded) return; // already open in the Editor
            var load = SceneManager.LoadSceneAsync(MainMenuScene, LoadSceneMode.Additive);
            load.completed += _ => SceneManager.SetActiveScene(SceneManager.GetSceneByName(MainMenuScene));
        }
    }
}
