using Microsoft.Windows.Storage.Pickers;

namespace Jockstar.Launcher;

static class Picker
{
    public static async Task<string?> SaveFile(string name, string extension, string kind)
    {
        var p = new FileSavePicker(App.Window.AppWindow.Id) { SuggestedFileName = name, DefaultFileExtension = extension };
        p.FileTypeChoices.Add(kind, [extension]);
        return (await p.PickSaveFileAsync())?.Path;
    }

    public static async Task<string?> Folder() => (await new FolderPicker(App.Window.AppWindow.Id).PickSingleFolderAsync())?.Path;
}
