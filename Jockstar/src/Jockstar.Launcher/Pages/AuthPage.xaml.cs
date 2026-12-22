using System.Text.RegularExpressions;
using Microsoft.UI.Xaml;
using Microsoft.UI.Xaml.Controls;
using Microsoft.UI.Xaml.Input;
using Windows.ApplicationModel.DataTransfer;

namespace Jockstar.Launcher.Pages;

public sealed partial class AuthPage : UserControl
{
    readonly Action _done;

    public AuthPage(Action done)
    {
        _done = done;
        InitializeComponent();
        Show(SignInForm);
        Loaded += (_, _) => LoginName.Focus(FocusState.Programmatic);
    }

    internal void Show(StackPanel form)
    {
        foreach (var f in new[] { SignInForm, RegisterForm, RecoverForm, CodesForm }) f.Visibility = Ui.Show(f == form);
        ErrorBox.Visibility = Visibility.Collapsed;
        (Heading.Text, Intro.Text) =
            form == SignInForm ? ("Sign in", "Use your Jockstar account.") :
            form == RegisterForm ? ("Create your account", "No email is needed. You get recovery codes in the next step.") :
            form == RecoverForm ? ("Set a new password", "Use one of the recovery codes from when you made your account. Other devices are signed out.") :
            ("Save your recovery codes", "They are the only way back in when you forget your password. Each code works once, and they are not shown again.");
    }

    internal void ShowStep(string step) => Show(step == "register" ? RegisterForm : step == "recover" ? RecoverForm : step == "codes" ? CodesForm : SignInForm);
    internal void ShowCodes(IReadOnlyList<string> codes) { Codes.Text = string.Join('\n', codes); Show(CodesForm); }

    void GoRegister_Click(object s, RoutedEventArgs e) => Show(RegisterForm);
    void GoRecover_Click(object s, RoutedEventArgs e) { RecoverName.Text = LoginName.Text; Show(RecoverForm); }
    void GoSignIn_Click(object s, RoutedEventArgs e) => Show(SignInForm);
    void Login_KeyDown(object s, KeyRoutedEventArgs e) { if (e.Key == Windows.System.VirtualKey.Enter) { e.Handled = true; Login_Click(s, e); } }

    void Fail(string text) { ErrorText.Text = text; ErrorBox.Visibility = Visibility.Visible; }

    async Task Run(Func<Task> action)
    {
        ErrorBox.Visibility = Visibility.Collapsed;
        Busy.Visibility = Visibility.Visible;
        LoginButton.IsEnabled = RegisterButton.IsEnabled = RecoverButton.IsEnabled = false;
        try { await action(); }
        catch (Exception e) { Fail(Ui.Message(e)); }
        Busy.Visibility = Visibility.Collapsed;
        LoginButton.IsEnabled = RegisterButton.IsEnabled = RecoverButton.IsEnabled = true;
    }

    async void Login_Click(object s, RoutedEventArgs e)
    {
        var (name, password) = (LoginName.Text.Trim(), LoginPassword.Password);
        if (name.Length == 0 || password.Length == 0) { Fail("Enter your username and password."); return; }
        await Run(async () => { await Svc.Account.LoginAsync(name, password); _done(); });
    }

    async void Register_Click(object s, RoutedEventArgs e)
    {
        var (name, display) = (NewName.Text.Trim(), NewDisplay.Text.Trim());
        if (!UsernameRule().IsMatch(name)) { Fail("A username has 3 to 20 letters, numbers, or underscores."); return; }
        if (NewPassword.Password.Length < 8) { Fail("Choose a password with at least 8 characters."); return; }
        if (NewPassword2.Password.Length > 0 && NewPassword2.Password != NewPassword.Password) { Fail("The two passwords are not the same."); return; }
        await Run(async () => ShowCodes(await Svc.Account.RegisterAsync(name, display.Length == 0 ? name : display, NewPassword.Password)));
    }

    async void Recover_Click(object s, RoutedEventArgs e)
    {
        if (RecoverPassword.Password.Length < 8) { Fail("Choose a password with at least 8 characters."); return; }
        await Run(async () => { await Svc.Account.RecoverAsync(RecoverName.Text.Trim(), RecoverCode.Text.Trim(), RecoverPassword.Password); _done(); });
    }

    void CopyCodes_Click(object s, RoutedEventArgs e)
    {
        var data = new DataPackage();
        data.SetText(Codes.Text.Replace("\n", "\r\n"));
        Clipboard.SetContent(data);
        ((Button)s).Content = "Copied";
    }

    async void SaveCodes_Click(object s, RoutedEventArgs e) => await Run(async () =>
    {
        if (await Picker.SaveFile("jockstar-recovery-codes", ".txt", "Text file") is { } file)
        {
            await File.WriteAllTextAsync(file, "Jockstar recovery codes for " + NewName.Text.Trim() + "\r\n\r\n" + Codes.Text.Replace("\n", "\r\n"));
            ((Button)s).Content = "Saved";
        }
    });

    void CodesDone_Click(object s, RoutedEventArgs e) => _done();

    [GeneratedRegex("^[a-zA-Z0-9_]{3,20}$")]
    private static partial Regex UsernameRule();
}
