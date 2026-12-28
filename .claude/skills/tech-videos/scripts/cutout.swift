// cutout IN.mp4 OUTDIR: writes one greyscale person matte per frame with macOS's Vision framework.
import AVFoundation; import Vision; import CoreImage; import Foundation
let a = CommandLine.arguments; let asset = AVURLAsset(url: URL(fileURLWithPath: a[1]))
let track = asset.tracks(withMediaType: .video)[0]; let rd = try AVAssetReader(asset: asset)
let out = AVAssetReaderTrackOutput(track: track, outputSettings: [kCVPixelBufferPixelFormatTypeKey as String: kCVPixelFormatType_32BGRA])
rd.add(out); rd.startReading(); let ctx = CIContext(); var n = 0
let seq = VNSequenceRequestHandler(); let rq = VNGeneratePersonSegmentationRequest()
rq.qualityLevel = .accurate; rq.outputPixelFormat = kCVPixelFormatType_OneComponent8
while let s = out.copyNextSampleBuffer() { autoreleasepool {
  guard let p = CMSampleBufferGetImageBuffer(s) else { return }
  try! seq.perform([rq], on: p); let m = CIImage(cvPixelBuffer: rq.results!.first!.pixelBuffer)
  let w = CGFloat(CVPixelBufferGetWidth(p)), h = CGFloat(CVPixelBufferGetHeight(p))
  let im = m.transformed(by: CGAffineTransform(scaleX: w/m.extent.width, y: h/m.extent.height))
  n += 1; try! ctx.writePNGRepresentation(of: im, to: URL(fileURLWithPath: a[2] + String(format: "/%04d.png", n)), format: .L8, colorSpace: CGColorSpace(name: CGColorSpace.linearGray)!)
} }
print(n, "frames")
