import Foundation
import Vision
import CoreGraphics
// Protect visible bodies and distinguish gestures. No face templates, personal
// identity database or relationship classification are created by this code.
func describePose(_ image:CGImage)->Row? {
    let request=VNDetectHumanBodyPoseRequest()
    guard (try? VNImageRequestHandler(cgImage:image,options:[:]).perform([request])) != nil,
          let found=request.results,!found.isEmpty else{return nil}
    typealias Joint=VNHumanBodyPoseObservation.JointName
    var frames=[[Double]](),hands=[(Int,CGPoint)](),centers=[CGPoint]()
    var raised=0,sitting=0,spread=0
    for body in found.prefix(8) {
        guard let joints=try? body.recognizedPoints(.all) else{continue}
        func get(_ k:Joint)->CGPoint?{
            guard let q=joints[k],q.confidence >= 0.38,q.x>=0,q.x<=1,q.y>=0,q.y<=1 else{return nil}
            return q.location
        }
        let keys:[Joint]=[.nose,.neck,.leftShoulder,.rightShoulder,.leftWrist,.rightWrist,.leftElbow,.rightElbow,.leftHip,.rightHip,.leftKnee,.rightKnee,.leftAnkle,.rightAnkle]
        let points=keys.compactMap(get)
        guard points.count>=5 else{continue}
        let xs=points.map{$0.x},ys=points.map{$0.y}
        let x=xs.min()!,y=ys.min()!,w=xs.max()!-x,h=ys.max()!-y
        guard w>0.018,h>0.055 else{continue}
        let index=frames.count
        frames.append([Double(x),Double(1-y-h),Double(w),Double(h)])
        let middle=get(.neck) ?? CGPoint(x:x+w/2,y:y+h*0.67)
        centers.append(middle)
        let wrists=[get(.leftWrist),get(.rightWrist)].compactMap{$0}
        for point in wrists{
            if point.y>middle.y+0.05*h {raised+=1}
            hands.append((index,point))
        }
        if wrists.count==2 && abs(wrists[0].x-wrists[1].x)>h*0.75{spread+=1}
        if let knee=get(.leftKnee) ?? get(.rightKnee),let hip=get(.leftHip) ?? get(.rightHip),
           abs(hip.y-knee.y)<h*0.15 && abs(hip.x-knee.x)>w*0.15{sitting+=1}
    }
    if frames.isEmpty{return nil}
    var near=false
    for (n,p) in hands{
        for (m,q) in centers.enumerated() where m != n {
            if hypot(p.x-q.x,p.y-q.y)<min(0.16,frames[m][3]*0.31){near=true}
        }
    }
    let motion=raised>=2 ? "双手举起":raised==1 ? "举手":spread>0 ? "张开双臂":sitting>0 ? "坐姿":"站坐"
    return ["people":frames.count,"motion":motion,"interact":near,"frames":frames]
}
