export KUBE_NS=st-ab1-tarabrina

kubectl apply -f mysql/secret.yaml -n $KUBE_NS
kubectl apply -f mysql/statefulset.yaml -n $KUBE_NS
kubectl apply -f mysql/service.yaml -n $KUBE_NS

KUBE_NS=$KUBE_NS envsubst < oncall/config.yaml | kubectl apply -f - -n $KUBE_NS
KUBE_NS=$KUBE_NS envsubst < oncall/deployment.yaml | kubectl apply -f - -n $KUBE_NS
KUBE_NS=$KUBE_NS envsubst < oncall/service.yaml | kubectl apply -f - -n $KUBE_NS
KUBE_NS=$KUBE_NS envsubst < oncall/ingress.yaml | kubectl apply -f - -n $KUBE_NS



