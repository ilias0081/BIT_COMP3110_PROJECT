#include "kernel/stat.h"
#include "kernel/types.h"
#include "user/user.h"

int
main(int argc, char *argv[])
{
  int i;

  // Print arguments separated by spaces.
  for(i = 1; i < argc; i++){
    write(1, argv[i], strlen(argv[i]));
    if(i < argc - 1){
      write(1, " ", 1);
    } else {
      write(1, "\n", 1);
    }
  }
  exit(0);
}
