using System;
using System.Windows;
namespace StashAssistant;
public partial class App : Application {
 protected override void OnStartup(StartupEventArgs e){
 AppDomain.CurrentDomain.UnhandledException+=(_,a)=>Maintenance.Record(a.ExceptionObject.ToString()??"Unhandled error");
 DispatcherUnhandledException+=(_,a)=>Maintenance.Record(a.Exception.ToString());
 base.OnStartup(e);
 }
}
