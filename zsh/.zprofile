typeset -U path PATH
path=(
    $HOME/.local/bin
    /usr/local/bin
    $path
    /Library/Frameworks/Python.framework/Versions/3.9/bin(N)
)
export PATH

export LANG=en_US.UTF-8
export EDITOR=vim

# newest installed JDK
jdks=(/Library/Java/JavaVirtualMachines/*/Contents/Home(Nn))
(( $#jdks )) && export JAVA_HOME=$jdks[-1]
unset jdks
