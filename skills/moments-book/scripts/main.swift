import Foundation
import AppKit
import ImageIO
import UniformTypeIdentifiers
import CryptoKit
import Vision
typealias Row = [String: Any]
struct Problem: LocalizedError {
    let message:String
    init(_ message:String){self.message=message}
    var errorDescription:String?{message}
}
func exifString(_ text:String?) -> String? {
    guard let t=text,t.utf8.count>=19 else{return nil}
    let parts=t.prefix(19).split(whereSeparator:{!$0.isNumber}).compactMap{Int($0)}
    guard parts.count==6,(1900...2199).contains(parts[0]),(1...12).contains(parts[1]),(1...31).contains(parts[2]),
          (0...23).contains(parts[3]),(0...59).contains(parts[4]),(0...59).contains(parts[5])else{return nil}
    return String(format:"%04d-%02d-%02dT%02d:%02d:%02d",parts[0],parts[1],parts[2],parts[3],parts[4],parts[5])
}
func jpg(_ base:CGImage,preview:Bool)throws->String{
    let bytes=NSMutableData()
    guard let cs=CGColorSpace(name:CGColorSpace.sRGB),
          let ctx=CGContext(data:nil,width:base.width,height:base.height,bitsPerComponent:8,bytesPerRow:0,space:cs,bitmapInfo:CGImageAlphaInfo.noneSkipLast.rawValue),
          let dest=CGImageDestinationCreateWithData(bytes,UTType.jpeg.identifier as CFString,1,nil) else{throw Problem("没有足够空间准备照片。")}
    let bounds=CGRect(x:0,y:0,width:base.width,height:base.height)
    ctx.setFillColor(CGColor(gray:1,alpha:1));ctx.fill(bounds);ctx.draw(base,in:bounds)
    guard let rgb=ctx.makeImage()else{throw Problem("颜色转换失败。")}
    CGImageDestinationAddImage(dest,rgb,[kCGImageDestinationLossyCompressionQuality:(preview ? 0.835:0.965)]as CFDictionary)
    guard CGImageDestinationFinalize(dest)else{throw Problem("无法编码本地预览。")}
    return bytes.base64EncodedString()
}
func pixels(_ src:CGImageSource,limit:Int,preview:Bool,orient:Int?=nil,classify:Bool=true)throws->Row{
    let props=CGImageSourceCopyPropertiesAtIndex(src,0,nil) as? [CFString:Any] ?? [:]
    let opts=[kCGImageSourceCreateThumbnailFromImageAlways:true,kCGImageSourceThumbnailMaxPixelSize:limit,
              kCGImageSourceCreateThumbnailWithTransform:true,kCGImageSourceShouldCacheImmediately:true] as CFDictionary
    guard var img=CGImageSourceCreateThumbnailAtIndex(src,0,opts)else{throw Problem("照片不在本地或格式不受支持。")}
    if let orient=orient,(props[kCGImagePropertyOrientation] as? Int ?? 1)==1,orient>1,
       let ci=CIImage(cgImage:img).oriented(forExifOrientation:Int32(orient)) as CIImage?,
       let converted=CIContext().createCGImage(ci,from:ci.extent){img=converted}
    var out:Row=["data":try jpg(img,preview:preview)]
    if preview && classify{
        let face=VNDetectFaceCaptureQualityRequest(),cat=VNClassifyImageRequest()
        try? VNImageRequestHandler(cgImage:img,options:[:]).perform([face,cat])
        // Whole-scene features are optional. A failing feature request must not
        // prevent decoding, face-aware framing, or the ordinary rule fallback.
        let scenery=VNGenerateImageFeaturePrintRequest()
        scenery.revision=VNGenerateImageFeaturePrintRequestRevision2
        try? VNImageRequestHandler(cgImage:img,options:[:]).perform([scenery])
        if let desc=scenery.results?.first,desc.elementType == .float,desc.data.count<=12288 {
            out["visual"]=desc.data.base64EncodedString()
        }
        out["vision"] = cat.results != nil
        out["labels"]=(cat.results ?? []).filter{$0.confidence>0.31}.prefix(20).map{$0.identifier.replacingOccurrences(of:"_",with:" ")}
        if !(face.results ?? []).isEmpty || (cat.results ?? []).prefix(15).contains(where:{["people","adult","child","person","human_body","portrait","face","clothing"].contains($0.identifier) && $0.confidence>0.24}) {
            if let pose=describePose(img){out["pose"]=pose}
        }
        let qualities=(face.results ?? []).compactMap{$0.faceCaptureQuality.map{Double($0)}}
        if !qualities.isEmpty{out["faceQuality"]=qualities.reduce(0,+)/Double(qualities.count)}
        out["faces"]=(face.results ?? []).prefix(20).map{obs->[Double]in
            let a=obs.boundingBox;return [a.minX,1-a.maxY,a.width,a.height].map{Double($0)}
        }
    }
    return out
}

func handle(_ line:String)throws->Row {
    let q=try JSONDecoder().decode([String:String].self,from:Data(line.utf8))
    guard let path=q["path"] else {throw Problem("path")}
    let url=URL(fileURLWithPath:path)
    let att=try url.resourceValues(forKeys:[.isUbiquitousItemKey,.ubiquitousItemDownloadingStatusKey])
    if att.isUbiquitousItem==true,att.ubiquitousItemDownloadingStatus == .notDownloaded{throw Problem("cloud")}
    guard let src=CGImageSourceCreateWithURL(url as CFURL,[kCGImageSourceShouldCache:false] as CFDictionary),
          let props=CGImageSourceCopyPropertiesAtIndex(src,0,nil) as? [CFString:Any] else{throw Problem("decode")}
    let ex=props[kCGImagePropertyExifDictionary] as? [CFString:Any]
    let original=exifString(ex?[kCGImagePropertyExifDateTimeOriginal] as? String)
    let digit=exifString(ex?[kCGImagePropertyExifDateTimeDigitized] as? String)
    var w=props[kCGImagePropertyPixelWidth] as? Int ?? 0,h=props[kCGImagePropertyPixelHeight] as? Int ?? 0
    if (props[kCGImagePropertyOrientation] as? Int ?? 1)>=5 {swap(&w,&h)}
    var r:Row=["w":w,"h":h,"capture":original ?? digit ?? "","source":original != nil ? "EXIF":digit != nil ? "digitized":"mtime"]
    if let dest=q["dest"] {
        let preview=q["mode"] != "full"
        let limit=preview ? 640 : min(12000,max(w,h))
        var features=try pixels(src,limit:limit,preview:preview,classify:q["mode"]=="vision")
        guard let encoded=features.removeValue(forKey:"data") as? String,let data=Data(base64Encoded:encoded) else{throw Problem("encode")}
        try data.write(to:URL(fileURLWithPath:dest),options:.atomic)
        r.merge(features){_,new in new}
    }
    return r
}
while let line=readLine(){
    autoreleasepool {
        var result:Row
        do {result=try handle(line)} catch {result=["error":error.localizedDescription]}
        if let out=try? JSONSerialization.data(withJSONObject:result){FileHandle.standardOutput.write(out)}
        FileHandle.standardOutput.write(Data([10]))
    }
}
