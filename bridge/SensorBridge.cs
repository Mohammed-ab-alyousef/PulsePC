// Read-only LibreHardwareMonitor adapter. One JSON response per stdin request.
using System;
using System.IO;
using System.Reflection;
using System.Collections;
using System.Collections.Generic;
using System.Web.Script.Serialization;

class SensorBridge
{
    static object Get(object obj, string name) { return obj.GetType().GetProperty(name).GetValue(obj, null); }
    static void Call(object obj, string name) { obj.GetType().GetMethod(name).Invoke(obj, null); }
    static void Visit(object hardware, List<object> output)
    {
        var sensors = new List<object>();
        string error = null;
        try { Call(hardware, "Update"); }
        catch (Exception ex) { error = ex.GetBaseException().Message; }
        if (error == null)
        {
            foreach (object sensor in (IEnumerable)Get(hardware, "Sensors"))
            {
                object value = Get(sensor, "Value");
                if (value != null && (float.IsNaN(Convert.ToSingle(value)) || float.IsInfinity(Convert.ToSingle(value)))) value = null;
                sensors.Add(new { name = Get(sensor, "Name"), type = Get(sensor, "SensorType").ToString(), value = value });
            }
        }
        output.Add(new { id = Get(hardware, "Identifier").ToString(), name = Get(hardware, "Name"), type = Get(hardware, "HardwareType").ToString(), sensors = sensors, error = error });
        foreach (object child in (IEnumerable)Get(hardware, "SubHardware")) Visit(child, output);
    }
    static int Main()
    {
        object computer = null;
        var json = new JavaScriptSerializer();
        Console.OutputEncoding = new System.Text.UTF8Encoding(false);
        try
        {
            string folder = AppDomain.CurrentDomain.BaseDirectory;
            AppDomain.CurrentDomain.AssemblyResolve += delegate(object sender, ResolveEventArgs args) {
                string dll = Path.Combine(folder, new AssemblyName(args.Name).Name + ".dll");
                return File.Exists(dll) ? Assembly.LoadFrom(dll) : null;
            };
            var library = Assembly.LoadFrom(Path.Combine(folder, "LibreHardwareMonitorLib.dll"));
            computer = Activator.CreateInstance(library.GetType("LibreHardwareMonitor.Hardware.Computer", true));
            computer.GetType().GetProperty("IsCpuEnabled").SetValue(computer, true, null);
            computer.GetType().GetProperty("IsGpuEnabled").SetValue(computer, true, null);
            Call(computer, "Open");
            string request;
            while ((request = Console.ReadLine()) != null && request != "quit")
            {
                try {
                    var devices = new List<object>();
                    foreach (object hardware in (IEnumerable)Get(computer, "Hardware")) Visit(hardware, devices);
                    Console.WriteLine(json.Serialize(new { devices = devices }));
                }
                catch (Exception ex) { Console.WriteLine(json.Serialize(new { error = ex.GetBaseException().Message })); }
                Console.Out.Flush();
            }
            return 0;
        }
        catch (Exception ex) { Console.Error.WriteLine(ex.GetBaseException().Message); return 1; }
        finally { if (computer != null) try { Call(computer, "Close"); } catch { } }
    }
}
