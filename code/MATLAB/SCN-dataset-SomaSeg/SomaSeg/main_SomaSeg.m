function main_SomaSeg(OUTPUTPATH,opt)
    disp('option: neuron identification');
    method_name = opt.method_neuronidentification;
    inputdatapath = [OUTPUTPATH,'/',opt.method_motioncorrection];
    inputName = Sortnat_Name(dir([inputdatapath,'/',opt.CellVideoFolderName,'*']));
    inputpathAll = [];
    outputpathAll = [];
    for idx = 1:size(inputName,1)
        inputpathAll{idx,1} = [inputdatapath,'/',inputName{idx,1},'/',opt.collection.processedvideo];
        outputpathAll{idx,1} = [OUTPUTPATH,'/',opt.method_neuronidentification,'/',inputName{idx,1}];
        if ~exist(outputpathAll{idx,1})
            mkdir(outputpathAll{idx,1});
        end
    end
    
    for idx = 1:size(inputpathAll,1)
        inputpath = inputpathAll{idx,1};
        outputpath = outputpathAll{idx,1};
        somaseg_MaskRCNN(inputpath,outputpath,opt);
    end
    disp('option: neuron identification, finished!');
end

