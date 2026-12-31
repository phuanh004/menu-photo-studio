// Select Subject on one photo, save the mask, close only the documents opened here.
app.displayDialogs = DialogModes.NO;
var src = __SRC__, out = __OUT__, doc = null, m = null, msg = "ok";
try {
  doc = app.open(new File(src));
  var d = new ActionDescriptor(); d.putBoolean(stringIDToTypeID("sampleAllLayers"), false);
  executeAction(stringIDToTypeID("autoCutout"), d, DialogModes.NO);
  var ch = doc.channels.add(); doc.selection.store(ch); doc.selection.deselect();
  doc.activeChannels = [ch]; doc.selection.selectAll(); doc.selection.copy(); doc.selection.deselect();
  m = app.documents.add(doc.width, doc.height, 72, "foodphoto-mask", NewDocumentMode.GRAYSCALE, DocumentFill.WHITE);
  m.paste(); m.flatten(); m.saveAs(new File(out), new PNGSaveOptions(), true, Extension.LOWERCASE);
} catch (e) { msg = "error: " + e; }
if (m) { app.activeDocument = m; m.close(SaveOptions.DONOTSAVECHANGES); }
if (doc) { app.activeDocument = doc; doc.close(SaveOptions.DONOTSAVECHANGES); }
msg;
