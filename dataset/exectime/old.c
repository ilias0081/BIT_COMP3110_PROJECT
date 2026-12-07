#include "kernel/types.h"
#include "user/user.h"

int main(int argc, char *argv[])
{
    if (argc < 2) {
        printf("usage: exectime command argument-list\n");
        exit(0);
    }

    printf("uptime: %d\n", uptime());
    int pid = fork();

    if (pid == 0) {
        // child process
        char *args[argc];
        
        for (int i = 1; i < argc; i++) {
            args[i - 1] = argv[i];
        }

        args[argc - 1] = 0;

        exec(args[0], args);

    } else {
        wait(0);
        printf("uptime: %d\n", uptime());
    }

    exit(0);
}