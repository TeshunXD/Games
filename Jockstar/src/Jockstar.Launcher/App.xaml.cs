using Microsoft.UI.Xaml;
namespace Jockstar.Launcher;
public partial class App : Application { public App() { InitializeComponent(); } 
 protected override void OnLaunched(LaunchActivatedEventArgs a){ new MainWindow().Activate(); } }
