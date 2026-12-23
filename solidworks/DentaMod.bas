Option Explicit

Private app As SldWorks.SldWorks
Private stage As String
Private tag As String
Private folder As String
Private activeManager As SldWorks.SketchManager

Public Sub main()
    On Error GoTo failed
    Dim shell As Object, dest As Object, fs As Object
    Dim partTpl As String, asmTpl As String, choice As VbMsgBoxResult
    Dim paths(1 To 8) As String, offsets As Variant, i As Long
    Dim doc As SldWorks.ModelDoc2, assy As SldWorks.AssemblyDoc
    Dim comp As SldWorks.Component2, math As SldWorks.MathUtility
    Dim matrix(0 To 15) As Double, data As Variant, actual As Variant
    Dim pose As SldWorks.MathTransform, k As Long

    folder = ""
    Set activeManager = Nothing
    stage = "Templates"
    Set app = Application.SldWorks
    Set fs = CreateObject("Scripting.FileSystemObject")
    partTpl = app.GetUserPreferenceStringValue(8)
    asmTpl = app.GetUserPreferenceStringValue(9)
    Require fs.FileExists(partTpl), "Set a default Part template."
    Require fs.FileExists(asmTpl), "Set a default Assembly template."
    choice = MsgBox("Yes = 18 mm grip A. No = 20 mm grip B.", vbYesNoCancel, "DentaMod")
    If choice = vbCancel Then Exit Sub
    stage = "Output directory"
    Set shell = CreateObject("Shell.Application")
    Set dest = shell.BrowseForFolder(0, "Select a short local folder for a new project", 1)
    If dest Is Nothing Then Exit Sub
    Require fs.FolderExists(dest.Self.Path), "Select a local folder."
    tag = "DM_" & Format$(Now, "yymmdd_hhnnss") & IIf(choice = vbYes, "_A", "_B")
    folder = fs.BuildPath(dest.Self.Path, tag)
    Require Len(folder) < 180, "Choose a shorter path."
    fs.CreateFolder folder
    offsets = Array(0, 14, 18, 62, 68, 68, 123, 160)
    For i = 1 To 8
        stage = "Part " & i
        paths(i) = BuildPart(i, choice = vbNo, partTpl)
    Next i

    stage = "Assembly"
    Set doc = app.NewDocument(asmTpl, 0, 0#, 0#)
    Require Not doc Is Nothing, "Cannot create assembly."
    Set assy = doc
    Set math = app.GetMathUtility
    matrix(0) = 1#: matrix(4) = 1#: matrix(8) = 1#: matrix(12) = 1#
    For i = 1 To 8
        stage = "Position component " & i
        doc.ClearSelection2 True
        Set comp = assy.AddComponent5(paths(i), 0, "", False, "", 0#, 0#, 0#)
        Require Not comp Is Nothing, "AddComponent5 failed."
        Require comp.Select4(False, Nothing, False), "Select component."
        If comp.IsFixed Then assy.UnfixComponent
        matrix(9) = CDbl(offsets(i - 1)) / 1000#
        data = matrix
        Set pose = math.CreateTransform(data)
        Set comp.Transform2 = pose
        Require comp.Select4(False, Nothing, False), "Select for fixing."
        assy.FixComponent
        Require comp.IsFixed, "Fix failed."
        actual = comp.Transform2.ArrayData
        For k = 0 To 12
            Require Abs(actual(k) - matrix(k)) < 0.0000001, "Transform mismatch."
        Next k
    Next i
    Require assy.GetComponentCount(True) = 8, "Wrong component count."
    stage = "Save assembly"
    SaveModel doc, folder & "\" & tag & ".SLDASM"
    MsgBox "Eight parts and assembly saved in " & folder, vbInformation
    Exit Sub
failed:
    Dim reason As String
    reason = stage & " [" & Err.Number & "] " & Err.Description
    On Error Resume Next
    If Not activeManager Is Nothing Then activeManager.AddToDB = False
    Set activeManager = Nothing
    If Len(folder) > 0 Then reason = reason & vbCrLf & "Check partial output: " & folder
    MsgBox reason, vbCritical
End Sub

Private Sub Require(ByVal condition As Boolean, ByVal reason As String)
    If Not condition Then Err.Raise vbObjectError + 410, "DentaMod", reason
End Sub

Private Sub SaveModel(ByVal doc As SldWorks.ModelDoc2, ByVal path As String)
    Dim errors As Long, warnings As Long, ok As Boolean
    doc.ClearSelection2 True
    Require doc.EditRebuild3, "Rebuild failed."
    doc.ShowNamedView2 "", 7
    doc.ViewZoomtofit2
    ok = doc.Extension.SaveAs(path, 0, 1, Nothing, errors, warnings)
    Require ok And errors = 0, "Save failed: " & errors
    If warnings <> 0 Then MsgBox "Save warning " & warnings & " for " & path
End Sub

Private Function BuildPart(ByVal n As Long, ByVal wide As Boolean, ByVal tpl As String) As String
    Dim doc As SldWorks.ModelDoc2, part As SldWorks.PartDoc
    Dim plane As SldWorks.Feature, feat As SldWorks.Feature
    Dim sm As SldWorks.SketchManager, seg As SldWorks.SketchSegment
    Dim sketchFeature As SldWorks.Feature, selection As SldWorks.SelectData
    Dim points As Variant, expected As Double, title As String
    Dim j As Long, k As Long, bodies As Variant, mass As Variant, body As SldWorks.Body2
    ' Paired local X and DIAMETER in mm, then reference volume in cubic mm.
    Select Case n
        Case 1
            title = "01_BluntCover"
            points = Array(0,6, 2,8, 10,14, 14,14, 14,11.8, 18,11.8, 18,0, 0,0)
            expected = 1909.795118
        Case 2
            title = "02_WindowSleeve"
            points = Array(0,14, 48,14, 48,12.4, 54,12.4, 54,12, 0,12)
            expected = 1815.050011
        Case 3
            title = "03_DummyCartridge"
            points = Array(0,11.6, 44,11.6, 44,0, 0,0)
            expected = 4650.059782
        Case 4
            title = "04_Grip"
            If wide Then
                points = Array(0,18, 3,21, 7,21, 11,20, 27,20, 35,21, 40,21, 40,16.4, 6,16.4, 6,12.8, 0,12.8)
                expected = 5048.790722
            Else
                points = Array(0,18, 3,20, 7,20, 11,18, 27,18, 35,21, 40,21, 40,16.4, 6,16.4, 6,12.8, 0,12.8)
                expected = 3486.110176
            End If
        Case 5
            title = "05_Housing"
            points = Array(0,16, 34,16, 34,21, 36,22, 97,22, 97,14, 0,14)
            expected = 15818.44261
        Case 6
            title = "06_DriveEnvelope"
            points = Array(0,13.6, 55,13.6, 55,0, 0,0)
            expected = 7989.698437
        Case 7
            title = "07_PowerEnvelope"
            points = Array(0,13.6, 37,13.6, 37,0, 0,0)
            expected = 5374.888039
        Case 8
            title = "08_RearCap"
            points = Array(0,13.6, 5,13.6, 5,22, 10,22, 13,18, 14,12, 14,0, 0,0)
            expected = 3751.689947
    End Select
    Set doc = app.NewDocument(tpl, 0, 0#, 0#)
    Require Not doc Is Nothing, "Cannot create part."
    Set part = doc
    Set plane = doc.FirstFeature
    Do Until plane Is Nothing
        If plane.GetTypeName2 = "RefPlane" Then Exit Do
        Set plane = plane.GetNextFeature
    Loop
    Require Not plane Is Nothing, "Missing front plane."
    Set sm = doc.SketchManager
    Require plane.Select2(False, 0), "Select front plane."
    sm.InsertSketch True
    Require Not sm.ActiveSketch Is Nothing, "Sketch unavailable."
    Set activeManager = sm
    sm.AddToDB = True
    For j = 0 To UBound(points) Step 2
        k = (j + 2) Mod (UBound(points) + 1)
        Set seg = sm.CreateLine(points(j) / 1000#, points(j+1) / 2000#, 0#, _
                                points(k) / 1000#, points(k+1) / 2000#, 0#)
        Require Not seg Is Nothing, "Profile segment failed."
    Next j
    Set seg = sm.CreateCenterLine(-0.01, 0#, 0#, -0.001, 0#, 0#)
    sm.AddToDB = False
    Set activeManager = Nothing
    Require Not seg Is Nothing, "Missing revolve axis."
    stage = title & " / revolve"
    Set sketchFeature = sm.ActiveSketch
    sm.InsertSketch True
    doc.ClearSelection2 True
    Set selection = doc.SelectionManager.CreateSelectData
    selection.Mark = 4
    Require seg.Select4(False, selection), "Select revolve axis."
    Require sketchFeature.Select2(True, 0), "Select revolve sketch."
    Set feat = doc.FeatureManager.FeatureRevolve2(True, True, False, False, False, False, _
        0, 0, 6.28318530717959, 0#, False, False, 0#, 0#, 0, 0#, 0#, True, True, True)
    Require Not feat Is Nothing, "Revolve failed."
    If n = 2 Then
        stage = title & " / window"
        CutWindow doc, plane
    End If
    stage = title & " / validation"
    Require doc.EditRebuild3, "Part rebuild failed."
    bodies = part.GetBodies2(0, False)
    Require IsArray(bodies), "Missing solid."
    Require UBound(bodies) = 0, "Expected a single solid."
    Set body = bodies(0)
    mass = body.GetMassProperties(1#)
    Require IsArray(mass), "No mass properties."
    Require Abs(mass(3)*1000000000# - expected) < 0.1, _
        "Volume (mm^3): " & mass(3)*1000000000# & " expected " & expected
    If n = 2 Then Require mass(2) < 0#, "Window on wrong side."
    BuildPart = folder & "\" & tag & "_" & title & ".SLDPRT"
    stage = title & " / save"
    SaveModel doc, BuildPart
End Function

Private Sub CutWindow(ByVal doc As SldWorks.ModelDoc2, ByVal plane As SldWorks.Feature)
    Dim sm As SldWorks.SketchManager, feat As SldWorks.Feature, profile As SldWorks.Feature
    Set sm = doc.SketchManager
    doc.ClearSelection2 True
    Require plane.Select2(False, 0), "Window plane unavailable."
    sm.InsertSketch True
    Require Not sm.ActiveSketch Is Nothing, "Window sketch unavailable."
    Set activeManager = sm
    sm.AddToDB = True
    sm.CreateLine 0.012, -0.003, 0#, 0.038, -0.003, 0#
    sm.CreateArc 0.038, 0#, 0#, 0.038, -0.003, 0#, 0.038, 0.003, 0#, 1
    sm.CreateLine 0.038, 0.003, 0#, 0.012, 0.003, 0#
    sm.CreateArc 0.012, 0#, 0#, 0.012, 0.003, 0#, 0.012, -0.003, 0#, 1
    sm.AddToDB = False
    Set activeManager = Nothing
    Set profile = sm.ActiveSketch
    sm.InsertSketch True
    doc.ClearSelection2 True
    Require profile.Select2(False, 0), "Select window profile."
    Set feat = doc.FeatureManager.FeatureCut4(True, False, True, 0, 0, 0.01, 0#, _
        False, False, False, False, 0#, 0#, False, False, False, False, _
        False, True, True, True, True, False, 0, 0#, False, False)
    Require Not feat Is Nothing, "Window cut failed."
End Sub
