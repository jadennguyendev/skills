// Lifts the subject out of a photo with Apple Vision (macOS 14 or later). Called by `shots.py cut`.
import CoreImage
import Foundation
import Vision

let args = CommandLine.arguments
guard args.count == 3, let image = CIImage(contentsOf: URL(fileURLWithPath: args[1]), options: [.applyOrientationProperty: true]) else {
  fputs("cannot read the photo\n", stderr); exit(1)
}
let request = VNGenerateForegroundInstanceMaskRequest(), handler = VNImageRequestHandler(ciImage: image)
do {
  try handler.perform([request])
  guard let found = request.results?.first else { fputs("no subject found\n", stderr); exit(1) }
  let mask = CIImage(cvPixelBuffer: try found.generateScaledMaskForImage(forInstances: found.allInstances, from: handler))
  let clear = CIImage(color: .clear).cropped(to: image.extent)
  let cut = image.applyingFilter("CIBlendWithMask", parameters: [kCIInputBackgroundImageKey: clear, kCIInputMaskImageKey: mask])
  try CIContext().writePNGRepresentation(of: cut, to: URL(fileURLWithPath: args[2]), format: .RGBA8, colorSpace: CGColorSpace(name: CGColorSpace.sRGB)!)
} catch { fputs("\(error)\n", stderr); exit(1) }
