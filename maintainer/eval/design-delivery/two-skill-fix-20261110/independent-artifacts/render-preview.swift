import AppKit
import WebKit
let app = NSApplication.shared
class Capture: NSObject, WKNavigationDelegate {
 let web = WKWebView(frame: NSRect(x:0,y:0,width:900,height:2200))
 func start() {web.navigationDelegate=self;web.loadFileURL(URL(fileURLWithPath:CommandLine.arguments[1]),allowingReadAccessTo:URL(fileURLWithPath:CommandLine.arguments[1]).deletingLastPathComponent())}
 func webView(_ webView: WKWebView, didFinish navigation: WKNavigation!) {
  DispatchQueue.main.asyncAfter(deadline:.now()+1) {
   self.web.evaluateJavaScript("document.body.scrollHeight") {value,error in
    let h = (value as? NSNumber)?.doubleValue ?? 4000
    self.web.setFrameSize(NSSize(width:900,height:h))
    DispatchQueue.main.asyncAfter(deadline:.now()+1) {
     self.web.takeSnapshot(with:nil) {im,err in
      guard let im=im,let t=im.tiffRepresentation,let b=NSBitmapImageRep(data:t),let data=b.representation(using:.png,properties:[:]) else {exit(1)}
      try! data.write(to:URL(fileURLWithPath:CommandLine.arguments[2]));exit(0)
     }
    }
   }
  }
 }
}
let cap=Capture();cap.start();app.run()
