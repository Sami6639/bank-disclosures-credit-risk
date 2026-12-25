from pathlib import Path
import subprocess as sp,os,sys,concurrent.futures as cf,fitz
os.environ['OMP_THREAD_LIMIT']='1'
folder=Path(sys.argv[1]);out=Path(sys.argv[2]);out.mkdir(parents=True,exist_ok=True);pdf=folder/'TBC23A.pdf'
def get(i):
 f=out/('%03d.txt'%(i+1))
 if f.exists():return
 doc=fitz.open(pdf)
 img=doc[i].get_pixmap(dpi=180,colorspace=fitz.csGRAY)
 txt=sp.check_output(['tesseract','stdin','stdout','--dpi','180','-l','eng'],input=img.tobytes('png'),stderr=sp.DEVNULL)
 f.write_bytes(txt)
if __name__=='__main__':
 with cf.ProcessPoolExecutor(6) as p:list(p.map(get,range(len(fitz.open(pdf)))))
 (out/'TBC23A.txt').write_bytes(b''.join(f.read_bytes()+b'\f' for f in sorted(out.glob('???.txt'))))
