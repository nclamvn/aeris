"""Independent owned-OS fixtures only; no old lock, registry or actor access."""
from pathlib import Path
import errno,fcntl,hashlib,json,os,select,signal,sys,tempfile,unittest
sys.path.insert(0,str(Path(__file__).resolve().parent))
import fence_component as F
HERE=Path(__file__).resolve().parent

def receive(fd):
    if not select.select([fd],[],[],5)[0]:raise AssertionError('OWNED_FIXTURE_TIMEOUT')
    return os.read(fd,4096)

class FenceIndependent(unittest.TestCase):
    def busy(self,paths):
        for p in paths:
            fd=F._open_lock(str(p))
            try:
                with self.assertRaises(OSError)as error:fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
                self.assertIn(error.exception.errno,(errno.EAGAIN,errno.EACCES))
            finally:os.close(fd)
    def test_actual_parent_death_after_admitted_check_delayed_write_keeps_fence(self):
        with tempfile.TemporaryDirectory(prefix='codex-tmp-fence-independent-',dir=HERE)as tmp:
            root=Path(tmp);paths=[root/'local.lock',root/'escrow.lock']
            for p in paths:p.touch(mode=0o600)
            expected=[F.observe_lock(str(p))for p in paths]
            payload=bytes(range(256))*512+b'X';(root/'observed.bin').write_bytes(payload)
            status_r,status_w=os.pipe();command_r,command_w=os.pipe();supervisor=os.fork();writer_pid=None
            if supervisor==0:
                os.close(status_r);os.close(command_w)
                s=F.SupervisorFence.acquire(*map(str,paths),expected=expected)
                child=os.fork()
                if child==0:
                    w=None
                    try:
                        w=s.writer_after_fork();observed=(root/'observed.bin').read_bytes()
                        w.check_ingress()  # Deliberately before the supervisor dies.
                        os.write(status_w,(json.dumps({'ready':os.getpid()})+'\n').encode())
                        if os.read(command_r,1)!=b'W':raise AssertionError('WRITE_ORDER')
                        try:w.check_ingress()
                        except F.FenceError as error:
                            if 'SUPERVISOR_EOF'not in str(error):raise
                        else:raise AssertionError('DEAD_PARENT_INGRESS_ACCEPTED')
                        self.busy(paths);self.assertFalse(w.check_drain()['drainAuthorityGranted'])
                        fd=os.open(root/'published.bin',os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
                        try:
                            n=os.pwrite(fd,observed,0);os.fsync(fd)
                        finally:os.close(fd)
                        self.assertEqual(n,len(observed))
                        os.write(status_w,(json.dumps({'written':n,'sha256':hashlib.sha256(observed).hexdigest()})+'\n').encode())
                        if os.read(command_r,1)!=b'C':raise AssertionError('CLOSE_ORDER')
                        w.close();w=None;os._exit(0)
                    except BaseException as error:
                        os.write(status_w,('ERROR:'+repr(error)).encode())
                        if w is not None:w.close()
                        os._exit(1)
                os.close(command_r);os.close(status_w)
                while True:signal.pause()
            os.close(status_w);os.close(command_r)
            try:
                message=receive(status_r);self.assertFalse(message.startswith(b'ERROR'),message)
                writer_pid=json.loads(message)['ready'];self.busy(paths)
                os.kill(supervisor,signal.SIGKILL);os.waitpid(supervisor,0);supervisor=None
                self.busy(paths);os.write(command_w,b'W')
                result=receive(status_r);self.assertFalse(result.startswith(b'ERROR'),result)
                result=json.loads(result);self.assertEqual(result['written'],131073)
                self.assertEqual(result['sha256'],hashlib.sha256(payload).hexdigest())
                self.assertEqual((root/'published.bin').read_bytes(),payload);self.busy(paths)
                os.write(command_w,b'C');self.assertEqual(receive(status_r),b'')
                replacement=F.SupervisorFence.acquire(*map(str,paths),expected=expected);replacement.close()
            finally:
                os.close(command_w);os.close(status_r)
                if supervisor is not None:
                    os.kill(supervisor,signal.SIGKILL);os.waitpid(supervisor,0)
                if writer_pid is not None:
                    try:os.kill(writer_pid,signal.SIGKILL)
                    except ProcessLookupError:pass

    def test_sibling_close_never_unlocks_another_inherited_description(self):
        with tempfile.TemporaryDirectory(prefix='codex-tmp-fence-sibling-',dir=HERE)as tmp:
            paths=[Path(tmp)/'local.lock',Path(tmp)/'escrow.lock']
            for p in paths:p.touch(mode=0o600)
            expected=[F.observe_lock(str(p))for p in paths]
            s=F.SupervisorFence.acquire(*map(str,paths),expected=expected)
            pipe_r,pipe_w=os.pipe();pid=os.fork()
            if pid==0:
                os.close(pipe_r)
                try:
                    w=s.writer_after_fork();w.check_ingress();w.close()
                    os.write(pipe_w,b'CLOSED');os._exit(0)
                except BaseException as error:
                    os.write(pipe_w,repr(error).encode());os._exit(1)
            os.close(pipe_w)
            try:
                self.assertEqual(receive(pipe_r),b'CLOSED');_,status=os.waitpid(pid,0);self.assertEqual(status,0)
                self.busy(paths)
                # Parent can still issue a new independently activated child;
                # the first sibling only closed its own references, never UN.
                r,w=os.pipe();child=os.fork()
                if child==0:
                    os.close(r)
                    try:
                        writer=s.writer_after_fork();writer.check_ingress();writer.close();os.write(w,b'OK');os._exit(0)
                    except BaseException as error:os.write(w,repr(error).encode());os._exit(1)
                os.close(w)
                try:
                    self.assertEqual(receive(r),b'OK');_,status=os.waitpid(child,0);self.assertEqual(status,0)
                finally:os.close(r)
                self.busy(paths)
            finally:os.close(pipe_r);s.close()

if __name__=='__main__':unittest.main()
