using System;
using System.IO;
using System.Text.RegularExpressions;
using System.Diagnostics;
namespace StashAssistant;
internal static class Maintenance {
 static readonly object Gate=new();
 public static string DirectoryPath=>Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),"StashAssistant19");
 public static string LogPath=>Path.Combine(DirectoryPath,"diagnostics.log");
 public static string Redact(string s)=>Regex.Replace(s??"",@"\b\d{5,}:[A-Za-z0-9_-]{10,}","[TOKEN REDACTED]");
 public static void Record(string s){try{lock(Gate){Directory.CreateDirectory(DirectoryPath);if(File.Exists(LogPath)&&new FileInfo(LogPath).Length>2_000_000)File.Move(LogPath,LogPath+".old",true);File.AppendAllText(LogPath,DateTimeOffset.Now.ToString("O")+" "+Redact(s)+Environment.NewLine);}}catch{}}
 public static string Profile(string name){name=name.Trim();if(!Regex.IsMatch(name,@"^[\p{L}\p{N} _-]{1,50}$"))throw new ArgumentException("Имя профиля: 1–50 букв, цифр, пробелов, _ или -");if(Regex.IsMatch(name,@"^(CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])$",RegexOptions.IgnoreCase))throw new ArgumentException("Недопустимое имя профиля");var dir=Path.Combine(DirectoryPath,"profiles");Directory.CreateDirectory(dir);return Path.Combine(dir,name+".json");}
 public static void Write(string path,string content){File.WriteAllText(path+".tmp",content);File.Move(path+".tmp",path,true);}
}
