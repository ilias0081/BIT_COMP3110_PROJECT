// Create a zombie process that
// must be reparented at exit.

#include "kernel/types.h"
#include "kernel/stat.h"
#include "user/user.h"

int
main(void)
{
  // Let the child exit before its parent.
  if(fork() > 0)
    pause(5);
  exit(0);
}
