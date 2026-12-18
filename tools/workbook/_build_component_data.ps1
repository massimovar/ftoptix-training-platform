# Consolidated: extract from Help Reference + categorize -> component-data.js
$ErrorActionPreference = 'Stop'
$ref = "C:\Program Files\Rockwell Automation\FactoryTalk Optix\Studio 1.7.4.11\Help\en\Reference"
$here = Split-Path -Parent $MyInvocation.MyCommand.Path

function Get-UICategory($name) {
  switch -Regex ($name) {
    'Style$|^StyleSheet$'                                              { return 'UI - Styles & Theming' }
    'Animation'                                                        { return 'UI - Animations' }
    'Event$|^Mouse|UserSelectionChanged|UserTextChanged|UserValueChanged|IdleTimeout|URLRedirection|MouseLongPress' { return 'UI - Events & Interaction' }
    'VirtualKeyboard|Keyboard'                                         { return 'UI - Keyboards & Input Methods' }
    'Chart|Gauge|Trend|Histogram|PieChart|XYChart|Sparkline|Axis|Pen|^Dial$|^Led$|WarningZone|Threshold' { return 'UI - Charts & Gauges' }
    '^DataGrid|^ListView|^ListBox'                                     { return 'UI - Data Display' }
    '^Panel$|^Container$|Layout|^ScrollView$|^Screen$|^Window$|^Dialog$|^Popup$|Accordion|NavigationPanel|^PanelLoader$|^Item$|^TabControl' { return 'UI - Containers & Layout' }
    '^Rectangle$|^Ellipse$|^PolyLine$|^Image$|SVGImage|MultiStateImage|^Video$|^WebBrowser$|^PdfViewer$|^Path$' { return 'UI - Shapes & Media' }
    '^Button$|^Label$|^TextBox$|^CheckBox$|^RadioButton$|^Switch$|Slider|^SpinBox$|^ToggleButton$|^DropDownButton$|DateTimePicker|DurationPicker|^EditableLabel$|^MomentaryButton$|^DelayedButton$|^ComboBox$|^TypeSelector$' { return 'UI - Input Controls' }
    '^PresentationEngine$|^UISession$|^BaseUIObject$'                  { return 'UI - Presentation & Session' }
    default                                                            { return 'UI - Data & Enum Types' }
  }
}

$nsCategory = @{
  'FTOptix-Core'='Model - Core Objects & Variables'; 'FTOptix-CoreBase'='Model - Core Objects & Variables'
  'FTOptix-CommunicationDriver'='Communication Drivers'; 'FTOptix-Modbus'='Communication Drivers'
  'FTOptix-RAEtherNetIP'='Communication Drivers'; 'FTOptix-S7TCP'='Communication Drivers'
  'FTOptix-S7TiaProfinet'='Communication Drivers'; 'FTOptix-OmronEthernetIP'='Communication Drivers'
  'FTOptix-OmronFins'='Communication Drivers'; 'FTOptix-MelsecQ'='Communication Drivers'
  'FTOptix-MelsecFX3U'='Communication Drivers'; 'FTOptix-TwinCAT'='Communication Drivers'
  'FTOptix-CODESYS'='Communication Drivers'; 'FTOptix-MicroController'='Communication Drivers'
  'FTOptix-SerialPort'='Communication Drivers'
  'FTOptix-OPCUAClient'='OPC UA - Client & Server'; 'FTOptix-OPCUAServer'='OPC UA - Client & Server'
  'FTOptix-Alarm'='Alarms'
  'FTOptix-Datalogger'='Data - Loggers & Stores'; 'FTOptix-EventLogger'='Data - Loggers & Stores'
  'FTOptix-Store'='Data - Loggers & Stores'; 'FTOptix-SQLiteStore'='Data - Loggers & Stores'
  'FTOptix-ODBCStore'='Data - Loggers & Stores'; 'FTOptix-InfluxDBStore'='Data - Loggers & Stores'
  'FTOptix-InfluxDBStoreLocal'='Data - Loggers & Stores'; 'FTOptix-InfluxDBStoreRemote'='Data - Loggers & Stores'
  'FTOptix-Retentivity'='Data - Loggers & Stores'
  'FTOptix-Recipe'='Recipes'; 'FTOptix-Report'='Reports'; 'FTOptix-NetLogic'='NetLogic'
  'FTOptix-MQTTClient'='MQTT'; 'FTOptix-AuditSigning'='Audit & Signing'
  'FTOptix-System'='System & Project'; 'FTOptix-HMIProject'='System & Project'
  'FTOptix-TagImporter'='System & Project'; 'FTOptix-NativeUI'='System & Project'; 'FTOptix-WebUI'='System & Project'
  'OPC-UA'='OPC UA - Base Information Model'; 'EngineeringUnits'='Localization & Engineering Units'
}
$kindTag = @{ 'ObjectTypes'='Object'; 'VariableTypes'='Variable'; 'DataTypes'='Data Type' }

$result = New-Object System.Collections.ArrayList
Get-ChildItem $ref -Directory | ForEach-Object {
  $ns = $_.Name
  foreach ($kind in 'ObjectTypes','VariableTypes','DataTypes') {
    $kd = Join-Path $_.FullName $kind
    if (-not (Test-Path $kd)) { continue }
    Get-ChildItem $kd -Filter *.html -File | ForEach-Object {
      $raw = Get-Content $_.FullName -Raw
      $name = [IO.Path]::GetFileNameWithoutExtension($_.Name)
      $meta = ''
      if ($raw -match '<meta name="description" content="([^"]*)"') { $meta = $matches[1] }
      $meta = $meta -replace '&amp;','&' -replace '&lt;','<' -replace '&gt;','>' -replace '&quot;','"' -replace '&#39;',"'"
      $meta = ($meta -replace '\s+',' ').Trim()
      $prose = $meta
      $bi = $meta.IndexOf('BrowseName')
      if ($bi -ge 0) { $prose = $meta.Substring(0,$bi).Trim(" .") }
      $st = ''
      if ($meta -match 'SuperType\s+(.+?)\s+(Properties|Children|Methods|References|BrowseName)') { $st = ($matches[1]).Trim() }
      if ([string]::IsNullOrWhiteSpace($prose)) {
        if ($st) { $desc = "Sub-type of $st." } else { $desc = '' }
      } else {
        $desc = $prose
        if ($desc.Length -gt 320) { $desc = $desc.Substring(0,317).TrimEnd() + '...' }
      }
      $cat = if ($ns -eq 'FTOptix-UI') { Get-UICategory $name }
             elseif ($nsCategory.ContainsKey($ns)) { $nsCategory[$ns] }
             else { $ns }
      [void]$result.Add([PSCustomObject]@{ name=$name; ns=$ns; kind=$kindTag[$kind]; cat=$cat; desc=$desc })
    }
  }
}

$json = $result | Sort-Object cat, name | ConvertTo-Json -Depth 3 -Compress
$content = "// Auto-generated from FactoryTalk Optix Help Reference (do not hand-edit). Regenerate via _build_component_data.ps1`r`n" +
           "// Descriptions are the official DITA short descriptions; where the product Help has no prose, the inheritance (Sub-type of X) is shown.`r`n" +
           "window.OPTIX_NODES = $json;`r`n"
Set-Content (Join-Path $here '..\..\course\authoring\site\component-reference\component-data.js') $content -Encoding UTF8
"Wrote component-data.js with $($result.Count) nodes."
"Empty desc (non OPC-UA): " + ($result | Where-Object { $_.desc -eq '' -and $_.ns -ne 'OPC-UA' }).Count
"Empty desc (all): " + ($result | Where-Object { $_.desc -eq '' }).Count
$result | Group-Object cat | Sort-Object Name | Select-Object Count, Name | Format-Table -AutoSize
