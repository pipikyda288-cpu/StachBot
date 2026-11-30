import cv2
import numpy as np

def unique_match(screen, template):
    """Reject invalid templates and ambiguous distinct peaks."""
    if screen.ndim != 2 or template.ndim != 2 or not template.size:
        raise ValueError('Нужны непустые изображения в оттенках серого')
    h,w=template.shape
    if h>screen.shape[0] or w>screen.shape[1] or template.std()<1:
        raise ValueError('Некорректный размер или однотонный шаблон')
    scores=cv2.matchTemplate(screen,template,cv2.TM_CCOEFF_NORMED)
    scores=np.where(np.isfinite(scores),scores,-1).astype(np.float32)
    _,best,_,(x,y)=cv2.minMaxLoc(scores)
    # Suppress only nearby peaks, not every partially overlapping candidate.
    dx=max(1,w//4);dy=max(1,h//4)
    scores[max(0,y-dy):y+dy+1,max(0,x-dx):x+dx+1]=-1
    _,second,_,_=cv2.minMaxLoc(scores)
    if second>=0.75 and best-second<0.04:
        return -1,x,y
    return best,x,y
