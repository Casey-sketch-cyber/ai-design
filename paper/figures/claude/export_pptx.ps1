param([string]$List,[int]$Width)
$p = New-Object -ComObject PowerPoint.Application
try { foreach($pair in $List.Split(';')){ $a=$pair.Split('|'); $d = $p.Presentations.Open($a[0],-1,0,0); $h=[int]($Width*$d.PageSetup.SlideHeight/$d.PageSetup.SlideWidth); $d.Slides(1).Export($a[1],'PNG',$Width,$h); $d.Close() } } finally { if($p.Presentations.Count -eq 0){$p.Quit()} }
